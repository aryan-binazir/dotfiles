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
- Codex threads close and reopen in `ar.triage` only without Codex's shared
  app-server, hence the shell rc alias `codex --no-daemon`.
- Smart Rename: connect `openai-codex` via `pi` then `/login` per machine. Keep
  credentials, logs and runtime state out of the checkout. Preserve manual names;
  avoid `rename-all` and resets.
- Agent integrations: after `setup.sh`, `herdr integration status` must read
  `current` for every agent installed here; `herdr integration install <agent>`
  fixes `outdated` and `not installed` alike. `ar.triage` reopens a thread from the
  session its integration reports: without it, settle asks to close for good.
  Never vendor or edit the installed Pi extension;
  if Pi settings exclude `herdr-agent-state.ts`, remove only that exclusion, then
  `/reload` Pi.

## Herdr app

Where `herdr-app` is installed it gets this setup too, herdr-triage included: triage
is the agents list in both Herdrs. `setup.sh` does all of it whenever `herdr-app` is
on PATH and skips it on a machine without the app. An app whose sidebar still has the
stock Agents list (no `~/.config/herdr-app/mods/triage/main.js`) is not set up yet.

Install `herdr-app` and `herdr-core` (Omarchy packages) and put `cargo`, `nvim` 0.10+,
`hunk` and `jq` on PATH, open the app, then run `setup.sh`. It:

1. links `stow/arch-linux/herdr-app/.config/herdr-app/` into `~/.config/herdr-app/`
   (`AGENTS.local.md` there describes the files);
2. installs herdr-triage's app mod: copies `herdr-app/mods/triage` from the
   `ar.triage` plugin checkout it has just updated to
   `~/.config/herdr-app/mods/triage`, on every run. The `ar` layout shows it in place
   of the Agents list; prefix `a` gives it the keyboard, prefix `w` goes to the next
   thread that needs Ar. After a triage release, rerun `setup.sh` to update the copy;
3. builds herdr-nvim from the plugin checkout, about 3-25 minutes, once per
   plugin update;
4. switches the app to the `ar` layout, which needs herdr-nvim's mods;
5. runs herdr-nvim's `app-install --tree nvim`, once per plugin update. `--tree nvim` makes
   the nvim key open nvim alone, as in the TUI.

- It stops at a file the app already wrote (`settings.json`, `keys.json`): merge
  that file into the dotfiles one, remove it and rerun.
- The install rewrites `keys.json` and `layouts/ar.json` only where they lack its
  edits, replacing the link with a file: copy the file over the dotfiles one, remove
  it and rerun. On any layout but `ar` it clones that layout and switches to the
  clone, hence step 4.
- `~/.cache/herdr-nvim-build` (900 MB) speeds rebuilds and records the installed
  checkout.
- Triage here comes from `setup.sh` alone. herdr-triage's own `install.sh` is for an
  app without these dotfiles: it would write an `alt-a` key into the linked
  `keys.json`. Never link or edit the copied mod; change it in herdr-triage.
- MCP clients drive the app through `herdr-triage mcp --app` in the client's own
  config (herdr-triage README, "Herdr app"); `setup.sh` leaves clients alone. Name
  that entry `herdr-app`: the plugin's is `herdr`, and each drives one Herdr,
  whichever the agent runs in.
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
then `herdr-app status` shows layout `ar` and no errors, and prefix `a` moves the
keyboard onto the agents list (its header turns to the accent color).
