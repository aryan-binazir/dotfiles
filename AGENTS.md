# Dotfiles

## Machine setup

For a new machine, restore, SSH setup or link repair, follow [bootstrap](docs/bootstrap.md).
Use the permanent checkout at `~/repos/dotfiles`. Preview changes and resume at
the first incomplete step. Keep unrelated setup out of ordinary edits.

For setup, agent upgrades or permission changes, follow [agent file protection](docs/agent-policy.md).
Audit and report gaps. Only Ar may change agent settings or automatic review
instructions, even indirectly. Ar runs the installers.

Only Ar manages GitHub account SSH keys. Never grant `gh` `admin:public_key`
or `write:public_key`. Check `gh auth status` after login and report either scope.

## Changes

- macOS and Arch Linux/Omarchy share tools and `stow/arch-linux/tmux/.config/tmux/tmux.conf`. Check callers and preserve shell-version and BSD/GNU compatibility.
- Edit sources and preserve installed links. Keep locations unless a move is requested. Update links and callers on both machines when moving. Never link to a temporary worktree.
- Maintain the link inventory in `stow/scripts/bootstrap`. Link named commands into `~/.local/bin` and helpers where callers expect them. Move local-only dev scripts here and link back. Never Stow all of `stow/scripts/`. Keep `shell/gw.bash` sourced so it can change the caller's directory.
- Ask before changing behavior or scope, overwriting configs or making hard-to-reverse changes. Reload live tmux only on request, with the installed config and existing server. Preserve sessions and runtime settings. Report a missing server.

## Read first

- tmux spinner, sound, notifications, daemon or click navigation — [agent attention](docs/tmux-agent-attention.md). Keep optional desktop integrations independent of core tmux and shell behavior.
- `gb`/`gw` cleanup — [branch cleanup](docs/git-branch-cleanup.md).
- Herdr, app setup, `hm` or the Codex alias — [Herdr](stow/arch-linux/herdr/.config/herdr/AGENTS.md). App keys, mods and layouts — [Herdr app](stow/arch-linux/herdr-app/.config/herdr-app/AGENTS.local.md).
- Omarchy [app placement and shortcuts](docs/omarchy.md) — Alt for workspaces and app launchers, Super+Q to close, Super+Ctrl+Q to lock.
- Neovim lives in `~/repos/neovim-config`. Private `~/repos/omarchy-setup` owns desktop recovery including Hyprland, Ghostty and keyd.

## Verification

Docs only — check paths and diff. Scripts — run syntax checks and relevant `tests/`.
Use private tmux servers. Verify installed targets and command lookup after link changes.
Report OS coverage and native gaps. Mocks cannot verify macOS permissions, notifications or focus.

Prune before adding. Keep only non-obvious repo constraints and conditional pointers.
Stay under 700 `o200k_base` tokens.
