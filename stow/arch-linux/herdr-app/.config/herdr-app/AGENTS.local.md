# Ar's setup

This app mirrors the Herdr TUI config, `~/.config/herdr/config.toml`: a key or look
changed in one changes in the other. The `ar` layout is a clone of `main`.

- `keys.json`: direct keys.
- `mods/ar-prefix`: prefix (`ctrl-b`) keys, resize mode, the close prompt, copy
  mode (`copy.js`) and the TUI hunk plugin's review keys (`hunk.js`).
- Hunk keys, here and in the TUI: `H` review, `R` send my notes to the tab's agent,
  `u` add them to my pending review of the branch's PR after a `y` (never submitted;
  a note stays in hunk unless hunk's diff of its file is the PR's and GitHub takes it), `v` reveal the
  agent notes saved for HEAD. `u`, `v` and the files are dotfiles'
  `stow/scripts/hunk-review`, under `${XDG_STATE_HOME:-~/.local/state}/hunk-review/`:
  - `<repo>/[<pr>-|any-]<HEAD sha>.json`: `{"base"?: "<ref>", "comments": [...]}`,
    written by an agent. `<repo>` is the main checkout's folder name, the sha is
    full, one file a sha, `comments` is `hunk session comment apply --stdin`'s. With
    `base` and a clean tree the app's `H` opens `hunk diff <base>...HEAD`.
  - `history.jsonl`: a line a note sent by `u` or the app's `R`: `ts`, `repo`, `target`
    (`agent` or the PR's URL), `file`, `line`, `body`.
- `mods/ar-picker`: the prefix's `s`, a vim-keyed cut of the stock `picker`
  (`g` still opens the stock one): spaces in their own order, numbered like
  `alt-1..9`; `j`/`k`, `J`/`K` space, `1`-`9`, `gg`/`G`, `enter`, `/` filter,
  `dd` then `y` closes a tab. After an app update, compare its `main.js` with
  `picker`'s.
- `mods/triage`: the sidebar's agents list, herdr-triage's mod for the app, outside
  dotfiles: `setup.sh` copies it from the installed TUI plugin, so change it in
  herdr-triage, not here. The prefix's `a` gives it the keyboard (`j`/`k`, `enter`,
  `s` settle, `z` snooze, `u`, `p`, `r`, `n` new agent, `U` undo); the prefix's `w`
  is its `triage.next`.
- `mods/ar-space`: records the space shown before this one for the prefix's `L`. It
  draws nothing; it is a 1px block in the `ar` layout because only a shown mod runs.
- `settings.json`: the TUI's status colors, accent and worktree directory.
- `mods/herdr-nvim`, `mods/herdr-nvim-header`: herdr-nvim's own install, outside
  dotfiles. It put the Files block, the sync block and pane headers in the `ar`
  layout and three keys in `keys.json`; the prefix's `e` and `E` call it. For a new
  machine or an upgrade, follow "Herdr app" in
  `~/repos/dotfiles/stow/arch-linux/herdr/.config/herdr/AGENTS.md`.

Personal files here are symlinks into
`~/repos/dotfiles/stow/arch-linux/herdr-app/.config/herdr-app/`. Create new ones
there, named `ar-<name>` for mods, then link them by running
`~/repos/dotfiles/stow/arch-linux/herdr/.config/herdr/setup.sh`; it links every
top-level file, `mods/*` and `layouts/*`.
