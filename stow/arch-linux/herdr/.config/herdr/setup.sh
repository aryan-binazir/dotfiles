#!/usr/bin/env bash
set -eu
die() { echo "setup.sh: $*" >&2; exit 1; }
src=$(cd "$(dirname "$0")" && pwd -P)
case $(git -C "$src" rev-parse --git-dir 2>/dev/null) in
*/worktrees/*) die "run from the permanent checkout" ;;
esac
cfg=$HOME/.config/herdr
for d in "$cfg" "$cfg/plugins" "$cfg/plugins/config"; do ! [ -L "$d" ] || die "$d is a symlink"; done
mkdir -p "$cfg/plugins/config" "$HOME/.local/bin"
list=$(herdr plugin list)
has() { case $list in *"$1"*) return 0 ;; esac; return 1; }
link() {
  [ -L "$2" ] && [ "$2" -ef "$1" ] && return
  ! [ -e "$2" ] && ! [ -L "$2" ] || die "$2 exists; not replacing"
  ln -sn "$1" "$2"
}
install() {
  has "disabled [github:$1@" && return
  has "github:$1@$2" || MISE_TRUSTED_CONFIG_PATHS=$cfg/plugins herdr plugin install "$1" ${2:+--ref "$2"}
}

for p in confirm-close last-workspace; do
  link "$src/plugins/$p" "$cfg/plugins/$p"
  state=--enabled
  has "disabled [local:$src/plugins/$p]" && state=--disabled
  herdr plugin link "$cfg/plugins/$p" "$state"
done
link "$src/config.toml" "$cfg/config.toml"
link "$(cd "$src/../../../../scripts" && pwd -P)/hm" "$HOME/.local/bin/hm"
app=$(cd "$src/../../../herdr-app/.config/herdr-app" && pwd -P)
mkdir -p "$HOME/.config/herdr-app/mods" "$HOME/.config/herdr-app/layouts"
for f in "$app"/*.* "$app"/mods/* "$app"/layouts/*; do link "$f" "$HOME/.config/herdr-app/${f#"$app"/}"; done
# Directory link: the plugin saves model-selection.json by atomic replacement.
link "$src/plugins/config/tab-smart-rename" "$cfg/plugins/config/tab-smart-rename"

install aryan-binazir/herdr-triage "$(git ls-remote https://github.com/aryan-binazir/herdr-triage HEAD | cut -f1)" # Cargo
install jhochenbaum/herdr-hunk-diff 2a3075c66b2739be286c9e2f03501c993b7b8b05 # Node 22.12+
install ChmaraX/herdr-nvim 2905408e1985db1a319b466ba9873f40e29f5e7a # nvim 0.10+; the app install needs this commit or later
install iurysza/herdr-tab-smart-rename 37a4c89e0dc35d234b8381337eced577eb517f8b # Bun 1.2.23+ on the server PATH

# The app: the triage plugin's mod for it, a copy that follows the installed plugin.
# Then, while its window is open, herdr-nvim's own install into Ar's layout. The
# layout needs herdr-nvim's mods, so it is shown only once the long build is done.
if command -v herdr-app >/dev/null; then
  triage=$(ls -dt "$cfg"/plugins/github-installations/ar.triage-*/*/checkout/herdr-app/mods/triage 2>/dev/null | head -1)
  if [ -n "$triage" ]; then
    rm -rf "$HOME/.config/herdr-app/mods/triage"
    cp -R "$triage" "$HOME/.config/herdr-app/mods/triage"
  fi
  if herdr-app status >/dev/null 2>&1; then
    installed=$HOME/.config/herdr-app/mods/herdr-nvim/main.js
    build=$HOME/.cache/herdr-nvim-build
    if ! [ -e "$installed" ]; then
      nvim=$(ls -dt "$cfg"/plugins/github-installations/chmarax.herdr-nvim-*/*/checkout | head -1)
      echo "setup.sh: building herdr-nvim for the app, about 25 minutes" >&2
      cargo build --release --locked --manifest-path "$nvim/Cargo.toml" --target-dir "$build"
    fi
    herdr-app do layout.switch --name ar >/dev/null
    [ -e "$installed" ] || "$build/release/herdr-nvim" app-install --source "$nvim" --tree nvim
  else
    echo "setup.sh: open the Herdr app and rerun to finish its setup" >&2
  fi
fi
