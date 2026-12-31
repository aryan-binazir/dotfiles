# Machine setup

Start in `~/repos/dotfiles`. Check each step before acting and resume at the
first gap. For a repair, limit changes to the requested component. Use a normal
login account. Keep secrets in local prompts and out of Git, logs and chat.

Preview development checkouts and dotfiles links before applying step 4.
For agent wiring, audit and report only. Ar runs the agent installers.
Only Ar may change Pi, Antigravity, Codex or Claude settings and automatic
review instructions, including through hooks, updates, links or parent directories.
Follow [agent file protection](agent-policy.md) even if global rules are absent.
Run its read-only audit as soon as available and report gaps.

## 1. GitHub access

Check `gh auth status`, `ssh-add -l` and `ssh -T git@github.com`. Verify a new
host fingerprint against [GitHub's published fingerprints](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints).
[Successful SSH authentication](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/testing-your-ssh-connection)
names the expected account and exits 1. GitHub access requires no inbound SSH server.

If access is missing, Ar selects an existing key or
[creates a new key](https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent)
with `ssh-keygen -t ed25519` at an unused path. Use the macOS login agent.
On Omarchy, the Bash config expects this systemd user socket.

```sh
systemctl --user enable --now ssh-agent.socket
export SSH_AUTH_SOCK="$XDG_RUNTIME_DIR/ssh-agent.socket"
```

Load the chosen key with `ssh-add ~/.ssh/id_ed25519` (adjust the path).
Ar registers the public key in [GitHub settings](https://github.com/settings/keys).
For CLI login, use `gh auth login -p ssh --skip-ssh-key`. Check `gh auth status`
for `admin:public_key` or `write:public_key`. If either appears, run
`gh auth refresh -h github.com -r admin:public_key,write:public_key` and
have Ar approve the reduced scopes. Recheck that both are absent.
Verify access with `git ls-remote git@github.com:aryan-binazir/dotfiles.git HEAD`
and repeat for `cc-config.git`. Then follow [First checkout](../README.md#first-checkout).

## 2. Choose the machine

- **Development environment** on macOS, Arch or Omarchy — continue to step 3.
- **Full Omarchy recovery** — after first login as `ar`, reuse or clone
  `git@github.com:aryan-binazir/omarchy-setup.git` into `~/repos/omarchy-setup`.
  Read its `AGENTS.md` and follow `RESTORE.md` through completion. Clone
  CC-config before restoring files because the snapshot writes inside it.
  Ar reviews `./restore -n` and runs the restore because the snapshot includes
  protected settings. At restore step 6, complete steps 3–6 below with
  `--neovim`, then return to the restore guide.
  Keep desktop packages, services, firewall and hardware changes in that runbook.

## 3. Prerequisites

Check `uname -s`, the login shell, `git --version`, `python3 --version`,
`uv --version` and `command -v gh tmux fzf rg pgrep`. Install missing tools
through the platform package manager. Python 3.12+ covers the uv scripts too.
Ensure `~/.local/bin` is on PATH. Check Git name and email locally.

- **macOS** uses Zsh and `fnm`. Check `command -v fnm` before linking the rc.
- **Omarchy** uses its Bash defaults and sources `~/.cargo/env`. Check both
  `/usr/share/omarchy/default/bash/rc` and the Rust environment file are readable.
- **Plain Arch** keeps its existing shell config. Add `~/.local/bin` to PATH
  and source `~/repos/dotfiles/shell/gw.bash` in interactive Bash for `gw`.

## 4. Checkouts and links

Run from the permanent Git checkout. Include `--neovim` on all three commands
to clone `aryan-binazir/neovim-config` once and link `~/.config/nvim`.
Omit it to leave the editor alone.

```sh
./stow/scripts/bootstrap --dry-run
./stow/scripts/bootstrap --apply
./stow/scripts/bootstrap --check
```

Use [the bootstrap inventory](../stow/scripts/bootstrap) for exact paths.
The preview prints every destination and source, including command aliases
and tmux helpers. It checks local origins without contacting GitHub.
Apply clones missing CC-config, Matt Pocock skills and TPM checkouts before
creating links. It leaves existing repositories, branches and local edits alone.
It never runs package managers, skill sync or hook installers.

A conflict blocks the entire plan. Compare the paths, including dangling links
and redirected directories. Ask before moving any existing file or retargeting
a link. Ar keeps a backup and merges local changes before retrying. After a
restore, pay particular attention to a regular `~/.bashrc` and a directory at
`~/.config/nvim`. Preserve `local.lua` and restore it through the new link
after reviewing any existing copy. Never clone a second editor checkout there.

Preview exits 0 with pending work. Check requires every selected item to match.
Both report conflicts. After an interrupted apply, preview again and resume.
To verify, require a clean check and inspect `command -v bootstrap sync_skills tm verify-gate`
in a fresh shell. On Bash, `type -a gw` should show the function and executable.

## 5. Agent instructions, skills and protections

Read `~/repos/cc-config/global/AGENTS.md` directly on first setup. This is the
shared file. The sibling repo's root `AGENTS.md` governs work inside CC-config.
Dotfiles keeps its own project instructions.

1. Ar installs and initializes the desired agents. Check their actual account
   directories. [Sync](../stow/scripts/sync_skills.py) targets default homes
   only and skips absent ones. For custom accounts, review paths separately.
2. Run `sync_skills --check` to audit instruction links. Ar runs
   `sync_skills --instructions-only` to create missing links and replace
   wrong ones offline, including Omarchy's, then rechecks. Regular files are
   kept and reported as conflicts. Move them aside. Confirm every expected app was detected.
   Start a fresh session in dotfiles and verify shared and project rules load.
3. Ar runs `sync_skills` for skills. This also checks instruction links,
   updates six upstream repos and may replace or prune managed skill links.
   It needs `~/repos/skills` and `~/repos/cc-config`. Leave the five sparse
   checkouts to this command. Verify installed skill links resolve to
   directories containing `SKILL.md`. A failed download can be retried independently.
4. Follow `~/repos/cc-config/AGENTS.md` for the hook checks. Ar installs Go,
   runs `make -C ~/repos/cc-config/agent-hooks install`, approves Codex hooks
   and configures Pi's extension separately. Ar also handles integrations
   that write agent settings.
5. Run `~/repos/dotfiles/stow/scripts/agent-policy` and report the exit code,
   affected harnesses, account paths and any unverified reviewers. Follow
   [the protection guide](agent-policy.md) for Ar's install and restart steps.
   Repeat the audit after upgrades or integration changes. A clean file audit
   alone cannot confirm live enforcement.

## 6. Applications and final checks

- In a new tmux session install plugins with `prefix I`. Check the picker
  with `prefix a`. For automated checks use a private server as described
  in [agent attention](tmux-agent-attention.md). Leave live sessions alone.
- For Herdr or Herdr App follow [Herdr setup and checks](../stow/arch-linux/herdr/.config/herdr/AGENTS.md).
  Ar runs integration installers. Recheck agent protections afterwards.
- If selected, verify `~/.config/nvim` resolves to `~/repos/neovim-config`
  and follow [Neovim's prerequisites](https://github.com/aryan-binazir/neovim-config#prerequisites).
  Skip its clone commands. Start from `local.lua.example` only if `local.lua` is absent.
- Report the OS, bootstrap and agent audit results, remaining conflicts,
  skipped components and anything that still needs a native test.
