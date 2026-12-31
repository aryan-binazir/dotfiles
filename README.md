# Dotfiles

Start here for Ar's macOS or Arch Linux/Omarchy development environment.
For a replacement Omarchy laptop, choose full recovery in the
[machine setup guide](docs/bootstrap.md).

## First checkout

Install Git, OpenSSH, GitHub CLI and Python 3.12+. Check existing access
before creating keys. Follow [GitHub access](docs/bootstrap.md#1-github-access)
if needed. Clone once into a permanent location.

```sh
mkdir -p ~/repos
git clone git@github.com:aryan-binazir/dotfiles.git ~/repos/dotfiles
cd ~/repos/dotfiles
./stow/scripts/bootstrap --dry-run
```

For an existing checkout, skip the clone. Open the agent in this directory
and ask it to follow [the setup guide](docs/bootstrap.md), or follow it yourself.
The preview lists expected repos and individual links. Resolve conflicts before
installing. Ar runs agent installers and changes protected settings.

## Reference

### tmux

Bootstrap links the shared config, its four helpers and `tm`, and clones TPM.
In a new tmux session press `prefix I` to install plugins.

### Verification queue

Bootstrap links `verify-gate`. Use it for heavy checks.

```sh
verify-gate -- go test ./internal/roster
verify-gate --full --label backend -- make check
verify-gate --status
```

On Linux the default pool has `max(2, pool CPUs / 2)` slots, where the pool
is three quarters of the allowed CPUs (see below), so each focused job gets
about two CPUs: 32 CPUs give 12 slots, 24 give 9, 16 give 6 and five or
fewer give 2. Other platforms default to two. `--help` shows this machine's
default. Focused jobs take one slot. A full job waits for running jobs to
finish and holds up later arrivals until it exits.
Nested calls share the outer allocation, so put `--full` on the outer command.
Only wrapped commands participate.

Use the same `VERIFY_GATE_SLOTS` across shells and agents. Don't set it per
command; the default is already shared. The private directory (0700)
defaults to `${XDG_RUNTIME_DIR:-/tmp}/verify-gate`. If
`XDG_RUNTIME_DIR` differs or is sometimes unset, export the same absolute
`VERIFY_GATE_DIR` everywhere to share one pool.
Slot files retain a command summary until reuse.
Avoid secrets in arguments and labels.

On Linux the gate sets aside a quarter of the caller's allowed CPUs, rounded
up, keeping at least one usable CPU. Each focused slot gets up to six CPUs.
Focused slots are disjoint when callers have the same allowed CPUs and
there's at least one usable CPU per slot. Different CPU masks can overlap.
A partial `--slots N` job gets the union of its slices. Full jobs get up to 12 CPUs.
Set `VERIFY_GATE_FOCUSED_CPUS` or `VERIFY_GATE_FULL_CPUS` to change these
limits within the pool.

On all platforms the child defaults to four Go and Cargo jobs (six for full)
and two TLA jobs, bounded by its CPU count. Set `GOMAXPROCS`,
`CARGO_BUILD_JOBS` or `TLA_JOBS` to override them. If a runner would choose
one TLA job based on CPU or memory, set `TLA_JOBS=1` to keep that limit.

The gate appends
`-XX:ParallelGCThreads=2` to `JAVA_TOOL_OPTIONS` unless it already sets
`ParallelGCThreads`, `ConcGCThreads` or `UseSerialGC`. Setting
`JAVA_TOOL_OPTIONS` disables TLC cache reuse in bball-lab-go.
Use `VERIFY_GATE_NO_CPU_CAP=1` to keep only the queue or
`VERIFY_GATE_BYPASS=1` to skip both.

### Herdr

Follow [Herdr setup](stow/arch-linux/herdr/.config/herdr/AGENTS.md)
for plugins and app configuration. Bootstrap supplies `hunk-review` for the
`prefix+u` and `prefix+v` popups.

### tmux agent attention

The agent spinner shows persistent unread checks, plays a completion sound, and
can send background desktop notifications on Linux and macOS. Ghostty pane
navigation is automatic where exact targeting is supported; other cases stay
informational. See [behavior, controls, and safe rollout](docs/tmux-agent-attention.md).

### Git branch cleanup

See [cleanup safeguards and branch recovery](docs/git-branch-cleanup.md) for `gb` and `gw`.

### Separate Configs

My Neovim config: https://github.com/aryan-binazir/neovim-config
