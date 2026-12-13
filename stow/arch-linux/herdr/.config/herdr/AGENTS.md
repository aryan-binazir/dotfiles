# Herdr

Config lives at `~/.config/herdr/`, not `~/.herdr`. On each machine run `setup.sh`
from `~/repos/dotfiles`; it owns links and plugins. Add plugins there after
reviewing their code, hooks and platforms: local ones under `plugins/`, third-party
unpinned. Avoid Shift+digit/punctuation keys. macOS is unverified.

- Before any Herdr work, run `setup.sh`: it installs every plugin at its repo's
  latest commit. Don't trust `herdr plugin update`; it can call a stale plugin current.
- `setup.sh` needs a terminal: `herdr plugin install` refuses a remote plugin without
  one. With none, run the refused `herdr plugin install <repo> --ref <HEAD> --yes`,
  then rerun `setup.sh`.
- Never run hunk-diff's `setup-keys` action; it writes into `config.toml`.
- Herdr learns Codex session ids only without Codex's shared app-server, hence the
  shell rc alias `codex --no-daemon`.
- Smart Rename: connect `openai-codex` via `pi` then `/login` per machine. Keep
  credentials, logs and runtime state out of the checkout. Preserve manual names;
  avoid `rename-all` and resets.
- Agent integrations: after `setup.sh`, `herdr integration status` must read
  `current` for every agent installed here; `herdr integration install <agent>`
  fixes `outdated` and `not installed` alike. Never vendor or edit the installed Pi
  extension; if Pi settings exclude `herdr-agent-state.ts`, remove only that exclusion, then
  `/reload` Pi.

## Herdr app

Where `herdr-app` is installed it gets this setup too. `setup.sh` does all of it
whenever `herdr-app` is on PATH and skips it on a machine without the app.

Install `herdr-app` and `herdr-core` (Omarchy packages) and put `cargo`, `nvim` 0.10+,
`hunk` and `jq` on PATH, open the app, then run `setup.sh`. It:

1. links `stow/arch-linux/herdr-app/.config/herdr-app/` into `~/.config/herdr-app/`
   (`AGENTS.local.md` there describes the files);
2. builds herdr-nvim from the plugin checkout, about 3-25 minutes, once per
   plugin update;
3. switches the app to the `ar` layout, which needs herdr-nvim's mods;
4. runs herdr-nvim's `app-install --tree nvim`, once per plugin update. `--tree nvim` makes
   the nvim key open nvim alone, as in the TUI.

- It stops at a file the app already wrote (`settings.json`, `keys.json`): merge
  that file into the dotfiles one, remove it and rerun.
- The install rewrites `keys.json` and `layouts/ar.json` only where they lack its
  edits, replacing the link with a file: copy the file over the dotfiles one, remove
  it and rerun. On any layout but `ar` it clones that layout and switches to the
  clone, hence step 3.
- `~/.cache/herdr-nvim-build` (900 MB) speeds rebuilds and records the installed
  checkout.
- A space on another machine runs `hunk` there.

Verified on Arch only.

## Verification

Check `herdr config check`, `herdr plugin list` and `herdr plugin action list
--plugin <id>`. Smart Rename: invoke `check-ai`, `start` and `status`, then require
exit 0 in `herdr plugin log list --plugin tab-smart-rename`, the selected model in
`check-ai` and a running worker; dispatch success is insufficient. A Pi turn inside
Herdr must show working, then idle/done in `herdr agent list`. Reload
(`herdr server reload-config`) only when asked; never stop the server. For the app:
`herdr-app check ~/.config/herdr-app/mods/<mod>` for each linked and herdr-nvim mod,
then `herdr-app status` shows layout `ar` and no errors.
