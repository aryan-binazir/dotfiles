# Ar's setup

This app mirrors the Herdr TUI config, `~/.config/herdr/config.toml`: a key or look
changed in one changes in the other. The `ar` layout is a clone of `main`.

- `keys.json`: direct keys.
- `mods/ar-prefix`: prefix (`ctrl-b`) keys, resize mode, the close prompt, copy
  mode (`copy.js`) and the TUI hunk plugin's review keys (`hunk.js`).
- `mods/ar-picker`: the prefix's `s`, a vim-keyed cut of the stock `picker`
  (`g` still opens the stock one); after an app update, compare its `main.js`
  with `picker`'s.
- `mods/ar-agents`: the sidebar's agents list, cut from `sheet-side` with
  two-line rows; after an app update, compare its `agents.js` and `sidebar.js`
  with `sheet-side`'s.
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
