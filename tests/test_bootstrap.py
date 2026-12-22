import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class BootstrapTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.root = self.home / "repos/dotfiles"
        self.bin = self.home / ".local/bin"
        self.script = self.root / "stow/scripts/bootstrap"
        shutil.copytree(ROOT / "stow", self.root / "stow")
        self.env = dict(
            os.environ,
            HOME=str(self.home),
            GIT_ALLOW_PROTOCOL="file",
            GIT_CONFIG_GLOBAL=str(self.home / ".gitconfig"),
        )
        subprocess.run(["git", "init", "-q", self.root], check=True, env=self.env)
        subprocess.run(
            ["git", "-C", self.root, "remote", "add", "origin", "https://github.com/aryan-binazir/dotfiles"],
            check=True,
            env=self.env,
        )
        # All clones are real, with network transports disabled.
        for name in (
            "aryan-binazir/cc-config",
            "mattpocock/skills",
            "tmux-plugins/tpm",
            "aryan-binazir/neovim-config",
        ):
            subprocess.run(
                ["git", "init", "--bare", "-q", self.home / "git" / (name + ".git")], env=self.env, check=True
            )
        (self.home / ".gitconfig").write_text(
            f'[url "{self.home}/git/"]\n insteadOf = https://github.com/\n insteadOf = git@github.com:\n'
        )

    def cli(self, *args, status=0, mac=False):
        command = [str(self.script)]
        if mac or not (sys.platform == "darwin" or Path("/etc/arch-release").exists()):
            # Exercise both inventories on non-Arch CI too.
            system = "darwin" if mac else "linux"
            command = [
                sys.executable,
                "-c",
                (
                    "import platform, runpy, sys; sys.argv.pop(0); "
                    f"sys.platform = '{system}'; "
                    "platform.freedesktop_os_release = lambda: {'ID':'arch'}; "
                    "runpy.run_path(sys.argv[0], run_name='__main__')"
                ),
                str(self.script),
            ]
        run = subprocess.run(
            [*command, *args], cwd=self.home, env=self.env, check=False, capture_output=True, text=True
        )
        self.assertEqual(run.returncode, status, run.stdout + run.stderr)
        return run.stdout + run.stderr

    def test_install_and_resume(self):
        self.assertIn("clone", self.cli())
        self.cli("--check", status=1)
        self.assertFalse(self.bin.exists())
        self.assertFalse((self.home / "repos/cc-config").exists())
        self.cli("--apply")
        self.assertFalse((self.home / ".config/nvim").exists())
        self.assertTrue((self.bin / "sync_skills").samefile(self.script.with_name("sync_skills.py")))
        self.assertTrue((self.home / ".config/tmux/scripts/ai-spinner.sh").is_symlink())
        self.assertFalse((self.home / ".codex").exists())
        self.assertEqual(shutil.which("bootstrap", path=str(self.bin)), str(self.bin / "bootstrap"))
        self.script = self.bin / "bootstrap"
        self.cli("--check")
        self.cli("--neovim", "--apply")
        self.assertTrue((self.home / ".config/nvim").samefile(self.home / "repos/neovim-config"))
        self.assertNotIn("clone", self.cli("--neovim", "--apply"))
        self.cli("--neovim", "--check")

    def test_mac_inventory(self):
        self.cli("--apply", mac=True)
        self.assertTrue((self.home / ".zshrc").samefile(self.root / "stow/mac/.zshrc"))
        self.assertFalse((self.home / ".bashrc").exists())
        self.assertFalse((self.bin / "update").exists())
        self.assertTrue((self.home / ".config/tmux/tmux.conf").is_symlink())

    def test_preflight_reports_all_conflicts_before_writes(self):
        self.bin.mkdir(parents=True)
        (self.bin / "gw").write_text("keep")
        (self.bin / "gb").symlink_to("dangling")
        (self.home / ".config").symlink_to(self.root)
        (self.home / "repos/skills").mkdir()
        result = self.cli("--apply", status=1)
        for reason in ("gw already exists", "gb already exists", "unsafe parent", "expected permanent"):
            self.assertIn(reason, result)
        self.assertFalse((self.home / "repos/cc-config").exists())
        self.assertFalse((self.bin / "tm").exists())
        self.assertEqual((self.bin / "gw").read_text(), "keep")
        self.assertEqual((self.bin / "gb").readlink(), Path("dangling"))

    def test_wrong_origin_and_temporary_checkout(self):
        subprocess.run(
            ["git", "-C", self.root, "remote", "set-url", "origin", "https://example.org/other"],
            check=True,
            env=self.env,
        )
        self.assertIn("unexpected origin", self.cli("--apply", status=1))
        self.script = Path(shutil.copy(self.script, self.home))
        self.assertIn("permanent checkout", self.cli("--apply", status=2))
