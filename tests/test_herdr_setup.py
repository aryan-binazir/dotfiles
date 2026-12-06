import os, shutil, subprocess, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERDR = "stow/arch-linux/herdr/.config/herdr"
APP = "stow/arch-linux/herdr-app/.config/herdr-app"
TRIAGE = "aryan-binazir/herdr-triage"
PLUGINS = (TRIAGE, "jhochenbaum/herdr-hunk-diff", "ChmaraX/herdr-nvim", "iurysza/herdr-tab-smart-rename")
OLD, NEW = "a" * 40, "b" * 40
HERDR_STUB = """#!/bin/sh
echo "$*" >>"$TEST_DIR/calls"
touch "$TEST_DIR/state"
case $2 in
list) cat "$TEST_DIR/state"; exit ;;
link) key="local:$(cd "$3" && pwd -P)"; line="${4#--} [$key]" ;;
*) [ "${MISE_TRUSTED_CONFIG_PATHS-}" = "$HOME/.config/herdr/plugins" ] || { echo "mise.toml not trusted" >&2; exit 1; }
   key="github:$3@"; line="enabled [$key${5:-main}]" ;;
esac
grep -vF "[$key" "$TEST_DIR/state" >"$TEST_DIR/kept"
{ cat "$TEST_DIR/kept"; echo "$line"; } >"$TEST_DIR/state"
"""
GIT_STUB = """#!/bin/sh
[ "$1" = ls-remote ] && [ -n "${TRIAGE_HEAD-}" ] || exit 128
printf '%s\\tHEAD\\n' "$TRIAGE_HEAD"
"""
# A closed window until $TEST_DIR/window exists.
APP_STUB = """#!/bin/sh
[ -e "$TEST_DIR/window" ] || { echo "herdr-app: no Herdr window" >&2; exit 2; }
[ "$1" != do ] || echo "herdr-app $*" >>"$TEST_DIR/app-calls"
"""
# Builds a herdr-nvim that installs the mod's main.js.
CARGO_STUB = """#!/bin/sh
echo "cargo $*" >>"$TEST_DIR/app-calls"
for target; do :; done
mkdir -p "$target/release"
cat >"$target/release/herdr-nvim" <<'NVIM'
#!/bin/sh
echo "herdr-nvim $*" >>"$TEST_DIR/app-calls"
mkdir -p "$HOME/.config/herdr-app/mods/herdr-nvim"
touch "$HOME/.config/herdr-app/mods/herdr-nvim/main.js"
NVIM
chmod +x "$target/release/herdr-nvim"
"""


class SetupTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        tmp = self.tmp = Path(temporary.name).resolve()
        for path in (HERDR, APP, "stow/scripts"):
            shutil.copytree(ROOT / path, tmp / path)
        (tmp / "bin").mkdir()
        for name, stub in (("herdr", HERDR_STUB), ("git", GIT_STUB), ("herdr-app", APP_STUB), ("cargo", CARGO_STUB)):
            (tmp / "bin" / name).write_text(stub)
            (tmp / "bin" / name).chmod(0o755)
        self.cfg = tmp / "home/.config/herdr"
        self.env = dict(os.environ, HOME=str(tmp / "home"), TEST_DIR=str(tmp),
                        PATH=f"{tmp}/bin:{os.environ['PATH']}")

    def setup_sh(self, head=OLD):
        (self.tmp / "calls").write_text("")
        env = dict(self.env, TRIAGE_HEAD=head) if head else self.env
        return subprocess.run(["bash", self.tmp / HERDR / "setup.sh"], env=env,
                              capture_output=True, text=True, timeout=10)

    def run_setup(self, head=OLD):
        result = self.setup_sh(head)
        self.assertEqual(result.returncode, 0, result.stderr)
        return (self.tmp / "calls").read_text()

    def relinks(self, confirm_close="--enabled"):
        return (f"plugin list\nplugin link {self.cfg}/plugins/confirm-close {confirm_close}\n"
                f"plugin link {self.cfg}/plugins/last-workspace --enabled\n")

    def installs(self, head, plugins=PLUGINS):
        return "".join(f"plugin install {p} --ref {head}\n" for p in plugins)

    def disable(self, key):
        state = self.tmp / "state"
        state.write_text("".join(line.replace("enabled [", "disabled [") if key in line else line
                                 for line in state.read_text().splitlines(keepends=True)))

    def test_links_registers_and_installs_heads_then_reruns_only_refresh_local_plugins(self):
        calls = self.run_setup()
        for name in ("config.toml", "plugins/confirm-close", "plugins/last-workspace",
                     "plugins/config/tab-smart-rename"):
            self.assertEqual(os.readlink(self.cfg / name), str(self.tmp / HERDR / name))
        for name in ("AGENTS.local.md", "keys.json", "settings.json", "mods/ar-prefix", "mods/ar-picker", "layouts/ar.json"):
            self.assertEqual(os.readlink(self.tmp / "home/.config/herdr-app" / name), str(self.tmp / APP / name))
        for name in ("hm", "hunk-review"):
            self.assertTrue((self.tmp / "home/.local/bin" / name).samefile(self.tmp / "stow/scripts" / name))
        self.assertEqual(calls, self.relinks() + self.installs(OLD))
        self.assertEqual(self.run_setup(), self.relinks())

    def test_app_gets_its_layout_and_herdr_nvim_once_its_window_is_open(self):
        closed = self.setup_sh()
        self.assertEqual(closed.returncode, 0, closed.stderr)
        self.assertIn("open the Herdr app and rerun", closed.stderr)
        self.assertFalse((self.tmp / "app-calls").exists())

        (self.tmp / "window").touch()
        checkout = self.cfg / "plugins/github-installations/chmarax.herdr-nvim-1/1-0/checkout"
        checkout.mkdir(parents=True)
        self.run_setup()
        layout = "herdr-app do layout.switch --name ar\n"
        installed = (f"cargo build --release --locked --manifest-path {checkout}/Cargo.toml"
                     f" --target-dir {self.tmp}/home/.cache/herdr-nvim-build\n" + layout +
                     f"herdr-nvim app-install --source {checkout} --tree nvim\n")
        self.assertEqual((self.tmp / "app-calls").read_text(), installed)
        self.run_setup()
        self.assertEqual((self.tmp / "app-calls").read_text(), installed + layout)

        update = self.cfg / "plugins/github-installations/chmarax.herdr-nvim-1/2-0/checkout"
        update.mkdir(parents=True)
        os.utime(update.parent, (os.stat(checkout.parent).st_mtime + 10,) * 2)
        self.run_setup(NEW)
        rebuilt = installed.replace(str(checkout), str(update))
        self.assertEqual((self.tmp / "app-calls").read_text(), installed + layout + rebuilt)

    def test_app_gets_the_triage_mod_of_the_installed_plugin(self):
        self.run_setup()
        self.assertFalse((self.tmp / "home/.config/herdr-app/mods/triage").exists())

        mod = self.cfg / "plugins/github-installations/ar.triage-1/1-0/checkout/herdr-app/mods/triage"
        mod.mkdir(parents=True)
        (mod / "main.js").write_text("one\n")
        (mod / "old.js").touch()
        self.run_setup()
        installed = self.tmp / "home/.config/herdr-app/mods/triage"
        self.assertEqual((installed / "main.js").read_text(), "one\n")
        self.assertFalse(installed.is_symlink())

        (mod / "main.js").write_text("two\n")
        (mod / "old.js").unlink()
        self.run_setup()
        self.assertEqual(sorted(f.name for f in installed.iterdir()), ["main.js"])
        self.assertEqual((installed / "main.js").read_text(), "two\n")

    def test_plugins_follow_upstream_head_and_stay_put_offline(self):
        self.run_setup()
        self.assertEqual(self.run_setup(NEW), self.relinks() + self.installs(NEW))
        self.assertEqual(self.run_setup(None), self.relinks())

    def test_disabled_plugins_stay_disabled(self):
        self.run_setup()
        self.disable("confirm-close]")
        self.disable(TRIAGE)
        self.assertEqual(self.run_setup(NEW), self.relinks("--disabled") + self.installs(NEW, PLUGINS[1:]))
        self.assertEqual(self.run_setup(NEW), self.relinks("--disabled"))

    def test_existing_destination_is_left_alone(self):
        self.cfg.mkdir(parents=True)
        (self.cfg / "config.toml").write_text("mine\n")
        result = self.setup_sh()
        self.assertIn("exists; not replacing", result.stderr)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.cfg / "config.toml").read_text(), "mine\n")

    def test_symlinked_parent_is_refused(self):
        self.cfg.mkdir(parents=True)
        (self.cfg / "plugins").symlink_to(self.tmp / HERDR / "plugins")
        result = self.setup_sh()
        self.assertIn("is a symlink", result.stderr)
