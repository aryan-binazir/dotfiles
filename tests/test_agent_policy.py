import json
import os
from pathlib import Path
import subprocess
import tempfile
import tomllib
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "stow/scripts/agent-policy"


class AgentPolicyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.env = dict(os.environ, HOME=str(self.home),
                        UV_CACHE_DIR=os.environ.get("UV_CACHE_DIR", str(Path.home() / ".cache/uv")))
        for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME", "PI_CODING_AGENT_DIR"):
            self.env.pop(name, None)
        self.pi = self.put(".pi/agent/settings.json", "{}")
        self.put("repos/pi-extensions/extensions/guardian/index.ts", "")
        self.claude = self.put(".claude/settings.json", '{"theme":"dark"}')
        self.codex = self.put(".codex/config.toml", "# keep\n[auto_review]\npolicy = '''\nFirst rule\n'''\n")
        self.codex.chmod(0o600)
        self.anti = self.put(".gemini/antigravity-cli/settings.json", '{"permissions":{"deny":["command(foo)"]}}')
        self.guardian = self.home / ".pi/agent/guardian/config.json"

    def put(self, path, content):
        dest = self.home / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content)
        return dest

    def check(self, status, *args):
        p = subprocess.run([SCRIPT, *args], env=self.env, text=True, capture_output=True, timeout=30)
        self.assertEqual(p.returncode, status, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def snapshot(self):
        return {p: (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.home.rglob("*") if p.is_file() and ".cache" not in p.parts}

    def test_audit_install_and_repeat(self):
        original = self.snapshot()
        self.check(1)
        self.assertEqual(original, self.snapshot())
        self.check(0, "--install")
        claude = json.loads(self.claude.read_text())
        self.assertEqual(claude["theme"], "dark")
        hard = claude["autoMode"]["hard_deny"]
        self.assertEqual(hard[0], "$defaults")
        self.assertTrue(self.codex.read_text().startswith("# keep"))
        self.assertEqual(self.codex.stat().st_mode & 0o777, 0o600)
        policy = tomllib.loads(self.codex.read_text())["auto_review"]["policy"]
        self.assertTrue(policy.startswith("First rule\n"))
        guardian = json.loads(self.guardian.read_text())["autoReview"]["extraPolicy"]
        deny = json.loads(self.anti.read_text())["permissions"]["deny"]
        self.assertIn("command(foo)", deny)
        for path in [self.pi, self.claude, self.codex, self.guardian, self.anti,
                     "/etc/codex/requirements.toml", self.home / ".gemini/config/config.json",
                     self.home / "repos/pi-extensions/extensions/guardian/prompts",
                     self.home / "repos/pi-extensions/personal-settings/guardian",
                     self.home / ".pi/agent/guardian/rules", self.home / ".codex/rules"]:
            self.assertIn(f"write_file({path})", deny)
            for text in [hard[-1], policy, guardian]:
                self.assertIn(str(path), text)
        installed = self.snapshot()
        self.check(0)
        self.check(0, "--install")
        self.assertEqual(installed, self.snapshot())
        self.anti.write_text("{}")
        self.assertIn("Antigravity needs update", self.check(1))

    def test_custom_policy_and_symlink(self):
        target = self.put("shared/claude.json", '{"autoMode":{"hard_deny":["custom"]}}')
        self.claude.unlink()
        self.claude.symlink_to(target)
        source = self.put(".pi/agent/guardian/custom.md", "existing")
        self.put(".pi/agent/guardian/config.json", '{"autoReview":{"policyFile":"custom.md","extraPolicy":"prior"}}')
        self.check(0, "--install")
        self.assertTrue(self.claude.is_symlink())
        self.assertEqual(json.loads(target.read_text())["autoMode"]["hard_deny"][0], "custom")
        self.assertEqual(source.read_text(), "existing")
        for path in [source, target, self.claude]:
            self.assertIn(f"write_file({path})", json.loads(self.anti.read_text())["permissions"]["deny"])
        self.assertTrue(json.loads(self.guardian.read_text())["autoReview"]["extraPolicy"].startswith("prior\n"))

    def test_first_override_needs_complete_baseline(self):
        self.codex.unlink()
        before = self.snapshot()
        self.assertIn("--codex-policy", self.check(2, "--install"))
        self.assertEqual(before, self.snapshot())
        baseline = self.put("policy.md", "Existing rule\n")
        self.check(0, "--install", "--codex-policy", baseline)
        self.assertIn("Existing rule", self.codex.read_text())
        self.check(0)

    def test_unreadable_or_external_policy_fails_before_writes(self):
        for text in ["{", '{"autoReview": {}, "autoReview": {}}',
                     '{"autoReview":{"extraPolicyFile":"external.md"}}']:
            self.put(".pi/agent/guardian/config.json", text)
            self.put(".pi/agent/guardian/external.md", "preserve")
            before = self.snapshot()
            self.check(2, "--install")
            self.assertEqual(before, self.snapshot())
