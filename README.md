# .dotfiles

Configuration files and scripts for my development environment, managed with GNU Stow.

## Structure

- `linux-framework-gnu-stow/` - Stow packages for Linux configs
- `dotconfig/` - Legacy config directory (being migrated)
- `gnome/`, `other/` - Additional configurations

## Installation

### Prerequisites

```bash
# Install GNU Stow
sudo dnf install stow  # Fedora
sudo apt install stow  # Ubuntu/Debian
```

### Setup

1. Clone this repository:
```bash
git clone <your-repo-url> ~/repos/dotfiles
cd ~/repos/dotfiles/linux-framework-gnu-stow
```

2. Backup existing configs (optional):
```bash
mkdir ~/backup-configs
cp ~/.bashrc ~/.bash_profile ~/backup-configs/
```

3. Stow packages (choose which ones you need):
```bash
# Shell configurations
stow -t ~ bash

# Window manager and applications  
stow -t ~ sway waybar ghostty kanshi
```

### Available Packages

- **bash** - Shell configuration (`.bashrc`, `.bash_profile`)
- **sway** - Wayland window manager config
- **waybar** - Status bar configuration
- **ghostty** - Terminal emulator config
- **kanshi** - Display configuration manager

### Security

- API keys and sensitive data are kept in `~/.api_keys` (not tracked in git)
- See `.gitignore` for full list of excluded sensitive files
- The `.gitconfig` is intentionally kept local and not managed by stow

### Dependencies

- tmux tpm
- pgrep
- fzf
- ripgrep
- sway Window Manager
- neovim
- tmux
- wofi

### tmux

macOS and Arch share one config. On each machine, link it and the helpers its
bindings call (keep any existing link that already points here):

```sh
mkdir -p ~/.config/tmux/scripts
ln -s "$PWD/stow/arch-linux/tmux/.config/tmux/tmux.conf" ~/.config/tmux/tmux.conf
for s in ai-spinner.sh tmux-agent-picker update-branches.sh window-checkout-names.sh; do
  ln -s "$PWD/stow/scripts/$s" ~/.config/tmux/scripts/$s
done
ln -s "$PWD/stow/scripts/tm" ~/.local/bin/tm
git clone https://github.com/tmux-plugins/tpm ~/.config/tmux/plugins/tpm
```

Then press `prefix I` to install plugins and `prefix q` to reload.

### Herdr

Herdr's `prefix+u`/`prefix+v` popups call `hunk-review`. On each machine:

```sh
ln -s "$PWD/stow/scripts/hunk-review" ~/.local/bin/hunk-review
```

### tmux agent attention

The agent spinner shows persistent unread checks, plays a completion sound, and
can send background desktop notifications on Linux and macOS. Ghostty pane
navigation is automatic where exact targeting is supported; other cases stay
informational. See [behavior, controls, and safe rollout](docs/tmux-agent-attention.md).

### Git branch cleanup

See [cleanup safeguards and branch recovery](docs/git-branch-cleanup.md) for `gb` and `gw`.

### Separate Configs

My Neovim config: https://github.com/aryan-binazir/neovim-config
