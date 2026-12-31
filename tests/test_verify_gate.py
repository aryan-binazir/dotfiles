import fcntl
import json
import os
import pty
from pathlib import Path
import select
import shlex
import signal
import subprocess
import tempfile
import time
import termios
import unittest


GATE = Path(__file__).resolve().parents[1] / "stow/scripts/verify-gate"
CPUS = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else []
CAPS = ("GOMAXPROCS", "CARGO_BUILD_JOBS", "TLA_JOBS", "JAVA_TOOL_OPTIONS")
PROBE = f"""
import json, os
cpus = sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else []
print(json.dumps([cpus, [os.getenv(key) for key in {CAPS!r}]]), flush=True)
"""


class VerifyGateTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {k: v for k, v in os.environ.items() if k not in CAPS and not k.startswith("VERIFY_GATE_")}
        self.env.update(VERIFY_GATE_DIR=str(self.root / "gate"), VERIFY_GATE_SLOTS="2")

    def gate(self, *args, stdin="", **env):
        return subprocess.run([GATE, *args], env={**self.env, **env}, text=True,
                              input=stdin, capture_output=True, timeout=5)

    def probe(self, *options, **env):
        result = self.gate(*options, "--", "python3", "-c", PROBE, **env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    @unittest.skipUnless(len(CPUS) >= 3, "needs two usable CPUs and headroom")
    def test_focused_slots_pin_disjoint_cpus(self):
        first = self.hold("--focused", script="python3 -c " + shlex.quote(PROBE) + "; read -r line")
        left, _ = json.loads(self.line(first.stdout))
        right, _ = self.probe("--focused")
        self.finish(first)
        self.assertTrue(left)
        self.assertEqual(len(left), len(right))
        self.assertTrue(set(left).isdisjoint(right))
        self.assertLess(set(left + right), set(CPUS))
        if len(CPUS) >= 16:
            self.assertEqual(len(left), 6)

    def test_default_slots_scale_with_cpu_pool(self):
        del self.env["VERIFY_GATE_SLOTS"]
        slots = max(2, len(CPUS) * 3 // 4 // 2)
        self.assertEqual(self.gate("--status").stdout.count("free"), slots)
        self.assertIn(f"default {slots} here", " ".join(self.gate("--help").stdout.split()))

    @unittest.skipUnless(CPUS, "needs CPU affinity")
    def test_full_uses_bounded_pool(self):
        full, _ = self.probe("--full")
        self.assertEqual(full, CPUS[:min(12, max(1, len(CPUS) * 3 // 4))])
        limited, env = self.probe("--slots", "all", VERIFY_GATE_FULL_CPUS="1")
        self.assertEqual(limited, CPUS[:1])
        self.assertEqual(env[:3], ["1", "1", "1"])

    @unittest.skipUnless(len(CPUS) >= 8, "needs three usable slots")
    def test_partial_allocation_uses_remaining_slots(self):
        self.env.update(VERIFY_GATE_SLOTS="3", VERIFY_GATE_FOCUSED_CPUS="1")
        first = self.hold()
        self.assertEqual(self.line(first.stdout), "ready")
        partial, _ = self.probe("--slots", "2")
        self.finish(first)
        stride = len(CPUS) // 4
        self.assertEqual(partial, [CPUS[stride], CPUS[2 * stride]])

    def test_child_tool_defaults(self):
        for mode, maximum in [("--focused", 4), ("--full", 6)]:
            with self.subTest(mode=mode):
                cpus, env = self.probe(mode)
                size = len(cpus) or os.cpu_count() or 1
                jobs = str(min(maximum, size))
                self.assertEqual(env, [jobs, jobs, str(min(2, size)), "-XX:ParallelGCThreads=2"])

    def test_caller_tool_settings_win(self):
        for options in ("-XX:ParallelGCThreads=2", '"-XX:ParallelGCThreads=5"',
                        r"-Dlabel=C:\ -XX:ParallelGCThreads=1", "-Dlabel=#tag -XX:+UseSerialGC",
                        "-Xmx1g\f-XX:ParallelGCThreads=3", "-Xmx1g\v-XX:ConcGCThreads=1",
                        "-Xmx2g -XX:+UseSerialGC", "-XX:ConcGCThreads=3"):
            with self.subTest(options=options):
                _, env = self.probe(GOMAXPROCS="7", CARGO_BUILD_JOBS="8", TLA_JOBS="9",
                                    JAVA_TOOL_OPTIONS=options)
                self.assertEqual(env, ["7", "8", "9", options])

    def test_java_properties_do_not_override_gc_flags(self):
        for options in ("-Xmx1g", "-Dlabel=-XX:ParallelGCThreads=99", '-Dlabel="uses -XX:+UseSerialGC"'):
            with self.subTest(options=options):
                _, env = self.probe(JAVA_TOOL_OPTIONS=options)
                self.assertEqual(env[3], options + " -XX:ParallelGCThreads=2")

    def test_opt_out_keeps_queue_and_bypass_skips_it(self):
        expected = [CPUS, [None, None, None, "-Xmx1g"]]
        self.env["JAVA_TOOL_OPTIONS"] = "-Xmx1g"
        self.assertEqual(self.probe(VERIFY_GATE_NO_CPU_CAP="1"), expected)
        full = self.hold("--full")
        self.assertEqual(self.line(full.stdout), "ready")
        queued = self.gate("--timeout", "0", "--", "true", VERIFY_GATE_NO_CPU_CAP="1")
        self.assertEqual(queued.returncode, 124)
        self.assertEqual(self.probe("--timeout", "0", VERIFY_GATE_BYPASS="1"), expected)
        self.finish(full)

    def test_nested_command_keeps_outer_cpu_and_tool_limits(self):
        for outer, inner in [("--focused", "--full"), ("--full", "--focused")]:
            nested = self.probe(outer, "--", GATE, inner, "--timeout", "0")
            self.assertEqual(nested, self.probe(outer))

    def test_passthrough(self):
        result = self.gate("--", "sh", "-c", 'cat; echo "$1" >&2; exit 37',
                           "sh", "--full", stdin="hello\n")
        self.assertEqual((result.returncode, result.stdout, result.stderr), (37, "hello\n", "--full\n"))

    def hold(self, *options, script='echo ready; read -r line'):
        job = subprocess.Popen([GATE, *options, "--", "sh", "-c", script],
                               env=self.env, cwd=self.root, text=True,
                               stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.addCleanup(job.communicate, timeout=5)
        return job

    def line(self, stream):
        self.assertTrue(select.select([stream], [], [], 5)[0], "no response")
        return stream.readline().strip()

    def finish(self, job):
        job.stdin.write("done\n")
        job.stdin.flush()
        self.assertEqual(job.wait(timeout=5), 0, job.stderr.read())

    def test_two_focused_jobs_overlap_and_third_uses_first_available_slot(self):
        first = self.hold("--focused")
        self.assertEqual(self.line(first.stdout), "ready")
        second = self.hold("--slots", "1")
        self.assertEqual(self.line(second.stdout), "ready")
        third = self.hold()
        self.assertIn("waiting", self.line(third.stderr))
        self.finish(second)
        self.assertIn("acquired slot 2 after", self.line(third.stderr))
        self.assertEqual(self.line(third.stdout), "ready")
        self.finish(first)
        self.finish(third)

    def test_full_drains_active_jobs_before_later_focused_jobs(self):
        first, second = self.hold(), self.hold()
        for job in (first, second):
            self.assertEqual(self.line(job.stdout), "ready")
        full = self.hold("--full")
        self.assertIn("waiting for full", self.line(full.stderr))
        self.finish(first)
        late = self.hold()
        self.assertIn("waiting", self.line(late.stderr))
        self.assertFalse(select.select([full.stdout, late.stdout], [], [], 0.15)[0])
        self.finish(second)
        self.assertEqual(self.line(full.stdout), "ready")
        self.assertFalse(select.select([late.stdout], [], [], 0.15)[0])
        self.finish(full)
        self.assertEqual(self.line(late.stdout), "ready")
        self.finish(late)

    def test_full_jobs_serialize_and_timeout_covers_queue_and_slots(self):
        first = self.hold("--slots", "all")
        self.assertEqual(self.line(first.stdout), "ready")
        expired = self.gate("--full", "--timeout", "0.1", "--", "echo", "ran")
        self.assertEqual((expired.returncode, expired.stdout), (124, ""))
        second = self.hold("--full")
        self.assertIn("waiting", self.line(second.stderr))
        queued = self.gate("--", "echo", "ran", VERIFY_GATE_TIMEOUT="0.1")
        self.assertEqual((queued.returncode, queued.stdout), (124, ""))
        self.assertIn("timed out", queued.stderr)
        self.finish(first)
        self.assertEqual(self.line(second.stdout), "ready")
        self.finish(second)
        self.assertEqual(self.gate("--full", "--timeout", "0", "--", "true").returncode, 0)

    def test_nested_and_bypassed_commands_do_not_queue(self):
        for outer, inner, held in [("--full", "--focused", "full"), ("--focused", "--full", "1")]:
            result = self.gate(outer, "--", GATE, inner, "--timeout", "0", "--",
                               "sh", "-c", 'echo "$VERIFY_GATE_HELD"')
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, held + "\n", ""))
        full = self.hold("--full")
        self.assertEqual(self.line(full.stdout), "ready")
        bypass = self.gate("--timeout", "0", "--", "echo", "ok", VERIFY_GATE_BYPASS="1")
        self.assertEqual((bypass.stdout, bypass.stderr), ("ok\n", ""))
        self.finish(full)

    def test_status_and_sigkill_use_kernel_ownership(self):
        self.env["VERIFY_GATE_SLOTS"] = "3"
        holder = self.hold("--slots", "2", "--label", "integration")
        self.assertEqual(self.line(holder.stdout), "ready")
        status = self.gate("--status")
        self.assertEqual(status.returncode, 0, status.stderr)
        self.assertEqual(status.stdout.count(f"pid={holder.pid}"), 2)
        for detail in ("integration", str(self.root.resolve()), "sh -c", "slot 3: free"):
            self.assertIn(detail, status.stdout)
        self.assertRegex(status.stdout, r"\d+\.\ds")
        waiting = self.hold("--full")
        self.assertIn("waiting", self.line(waiting.stderr))
        holder.kill()
        self.assertEqual(holder.wait(timeout=5), -signal.SIGKILL)
        self.assertEqual(self.line(waiting.stdout), "ready")
        self.finish(waiting)
        self.assertEqual(self.gate("--status").stdout, "slot 1: free\nslot 2: free\nslot 3: free\n")

    def test_signals_reach_grandchild_and_locks_last_until_child_exits(self):
        script = """
import signal, subprocess, sys
signal.signal(signal.SIGTERM, lambda *_: None)
signal.signal(signal.SIGINT, lambda *_: None)
child = subprocess.Popen([sys.executable, "-c", "import time; print('ready', flush=True); time.sleep(10)"])
print(child.wait(), flush=True)
input()
"""
        for sig in (signal.SIGTERM, signal.SIGINT):
            with self.subTest(sig=sig):
                job = self.hold("--full", script="exec python3 -c " + shlex.quote(script))
                self.assertEqual(self.line(job.stdout), "ready")
                job.send_signal(sig)
                self.assertEqual(self.line(job.stdout), str(-sig))
                self.assertEqual(self.gate("--timeout", "0", "--", "true").returncode, 124)
                self.finish(job)

    def test_private_runtime_directory_and_unsafe_paths(self):
        directory = self.root / "verify-gate"
        self.env.update(XDG_RUNTIME_DIR=str(self.root), VERIFY_GATE_DIR="")
        self.assertEqual(self.gate("--status").returncode, 0)
        self.assertEqual(directory.stat().st_mode & 0o777, 0o700)
        link = self.root / "link"
        link.symlink_to(directory)
        self.assertNotEqual(self.gate("--", "true", VERIFY_GATE_DIR=str(link)).returncode, 0)
        slot = directory / "slot-1.lock"
        slot.unlink()
        target = self.root / "untouched"
        target.write_text("safe")
        slot.symlink_to(target)
        self.assertNotEqual(self.gate("--", "true").returncode, 0)
        self.assertEqual(target.read_text(), "safe")

    def test_bad_configuration_fails_before_launch(self):
        for value in ("0", "-1", "abc"):
            result = self.gate("--", "echo", "ran", VERIFY_GATE_FOCUSED_CPUS=value)
            self.assertEqual((result.returncode, result.stdout), (2, ""))
        for options in [("--slots", "0"), ("--slots", "3"), ("--slots", ""),
                        ("--timeout", "-1"), ("--timeout", "nan")]:
            with self.subTest(options=options):
                result = self.gate(*options, "--", "echo", "ran")
                self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertEqual(self.gate("--", "true", VERIFY_GATE_SLOTS="0").returncode, 2)

    def test_short_timeout_checks_for_a_released_slot_before_expiry(self):
        first, second = self.hold(), self.hold()
        for job in (first, second):
            self.assertEqual(self.line(job.stdout), "ready")
        waiting = self.hold("--timeout", "0.04")
        self.assertIn("waiting", self.line(waiting.stderr))
        self.finish(second)
        self.assertEqual(self.line(waiting.stdout), "ready")
        self.finish(waiting)
        self.finish(first)

    def terminal(self):
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)

        def take_terminal():
            os.setsid()
            fcntl.ioctl(0, termios.TIOCSCTTY, 0)

        return master, slave, take_terminal

    def test_foreground_command_can_read_both_stdin_and_controlling_terminal(self):
        master, slave, take_terminal = self.terminal()
        os.write(master, b"stdin\nterminal\nrestored\n")
        script = """
"$1" -- sh -c 'read -r a && read -r b </dev/tty && echo "$a-$b"' &&
read -r c </dev/tty && echo "$c"
"""
        result = subprocess.run(["sh", "-c", script, "sh", GATE], env=self.env,
                                preexec_fn=take_terminal, stdin=slave, text=True,
                                capture_output=True, timeout=5)
        self.assertEqual(result.stdout, "stdin-terminal\nrestored\n", result.stderr)

    def test_paused_waiter_cannot_launch_after_deadline(self):
        holder = self.hold("--full")
        self.assertEqual(self.line(holder.stdout), "ready")
        waiter = self.hold("--timeout", "0.1", script="echo ran")
        self.assertIn("waiting", self.line(waiter.stderr))
        waiter.send_signal(signal.SIGSTOP)
        try:
            time.sleep(0.15)
            self.finish(holder)
        finally:
            waiter.send_signal(signal.SIGCONT)
        self.assertEqual(waiter.wait(timeout=5), 124)
        self.assertEqual(waiter.stdout.read(), "")

    def interactive_shell(self):
        master, slave, take_terminal = self.terminal()
        shell = subprocess.Popen(["bash", "--norc", "--noprofile", "-i"],
                                 stdin=slave, stdout=slave, stderr=slave, preexec_fn=take_terminal,
                                 env={**self.env, "PS1": "gate$ ", "HISTFILE": "/dev/null", "TERM": "dumb"})

        def read_until(marker):
            output = b""
            while marker not in output:
                self.assertTrue(select.select([master], [], [], 3)[0], output)
                output += os.read(master, 4096)
            return output

        def cleanup():
            group = os.tcgetpgrp(master)
            if group > 0 and group != shell.pid:
                os.killpg(group, signal.SIGKILL)
            shell.kill()
            shell.wait(timeout=5)

        self.addCleanup(cleanup)
        read_until(b"gate$ ")
        return master, read_until

    def test_ctrl_z_stops_the_pipeline_and_fg_resumes_it(self):
        master, read_until = self.interactive_shell()
        for suffix in ("", " | cat"):
            with self.subTest(suffix=suffix):
                command = f"{shlex.quote(str(GATE))} --full -- sh -c 'echo ready; read -r x; echo got-$x'{suffix}"
                os.write(master, (command + "\n").encode())
                read_until(b"ready\r\n")
                os.write(master, b"\x1a")
                read_until(b"gate$ ")
                self.assertEqual(self.gate("--status").stdout.count("mode=full"), 2)
                os.write(master, b"fg\n")
                read_until(b"echo got-$x")
                os.write(master, b"resume\n")
                self.assertIn(b"got-resume", read_until(b"gate$ "))
                self.assertEqual(self.gate("--status").stdout.count("free"), 2)

    def test_ctrl_z_after_bg_and_fg_stops_the_running_child(self):
        master, read_until = self.interactive_shell()
        fifo = self.root / "input"
        os.mkfifo(fifo)
        fd = os.open(fifo, os.O_RDWR)
        self.addCleanup(os.close, fd)
        command = f"{shlex.quote(str(GATE))} -- cat <{shlex.quote(str(fifo))}"
        os.write(master, (command + "\n").encode())
        os.write(fd, b"ready\n")
        read_until(b"ready\r\n")
        os.write(master, b"\x1a")
        read_until(b"gate$ ")
        os.write(master, b"bg\n")
        read_until(b"gate$ ")
        os.write(fd, b"running\n")
        read_until(b"running\r\n")
        os.write(master, b"fg\n")
        read_until(b"verify-gate")
        os.write(master, b"\x1a")
        read_until(b"gate$ ")
        os.write(fd, b"resumed\n")
        self.assertFalse(select.select([master], [], [], 0.2)[0])
        os.write(master, b"fg\n")
        read_until(b"resumed\r\n")
        os.write(master, b"\x03")
        read_until(b"gate$ ")
