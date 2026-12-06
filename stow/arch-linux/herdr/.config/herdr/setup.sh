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
# Every plugin follows its repo's HEAD; offline, an installed one stays put.
install() {
  has "disabled [github:$1@" && return
  head=$(git ls-remote "https://github.com/$1" HEAD | cut -f1)
  has "github:$1@$head" || MISE_TRUSTED_CONFIG_PATHS=$cfg/plugins herdr plugin install "$1" ${head:+--ref "$head"}
}

for p in confirm-close last-workspace; do
  link "$src/plugins/$p" "$cfg/plugins/$p"
  state=--enabled
  has "disabled [local:$src/plugins/$p]" && state=--disabled
  herdr plugin link "$cfg/plugins/$p" "$state"
done
link "$src/config.toml" "$cfg/config.toml"
for s in hm hunk-review; do link "$(cd "$src/../../../../scripts" && pwd -P)/$s" "$HOME/.local/bin/$s"; done
app=$(cd "$src/../../../herdr-app/.config/herdr-app" && pwd -P)
mkdir -p "$HOME/.config/herdr-app/mods" "$HOME/.config/herdr-app/layouts"
for f in "$app"/*.* "$app"/mods/* "$app"/layouts/*; do link "$f" "$HOME/.config/herdr-app/${f#"$app"/}"; done
# Directory link: the plugin saves model-selection.json by atomic replacement.
link "$src/plugins/config/tab-smart-rename" "$cfg/plugins/config/tab-smart-rename"

install aryan-binazir/herdr-triage # Cargo
install jhochenbaum/herdr-hunk-diff # Node 22.12+
install ChmaraX/herdr-nvim # nvim 0.10+
install iurysza/herdr-tab-smart-rename # Bun 1.2.23+ on the server PATH

# The app: the triage plugin's mod for it, a copy that follows the installed plugin.
# Then, while its window is open, herdr-nvim's own install into Ar's layout, redone
# whenever the plugin updates. The layout needs herdr-nvim's mods, so it is shown
# only once the long build is done.
if command -v herdr-app >/dev/null; then
  triage=$(ls -dt "$cfg"/plugins/github-installations/ar.triage-*/*/checkout/herdr-app/mods/triage 2>/dev/null | head -1)
  if [ -n "$triage" ]; then
    rm -rf "$HOME/.config/herdr-app/mods/triage"
    cp -R "$triage" "$HOME/.config/herdr-app/mods/triage"
  fi
  if herdr-app status >/dev/null 2>&1; then
    installed=$HOME/.config/herdr-app/mods/herdr-nvim/main.js
    build=$HOME/.cache/herdr-nvim-build
    nvim=$(ls -dt "$cfg"/plugins/github-installations/chmarax.herdr-nvim-*/*/checkout | head -1)
    current=
    [ -e "$installed" ] && [ "$(cat "$build/app-installed" 2>/dev/null)" = "$nvim" ] && current=1
    if [ -z "$current" ]; then
      echo "setup.sh: building herdr-nvim for the app, about 25 minutes" >&2
      cargo build --release --locked --manifest-path "$nvim/Cargo.toml" --target-dir "$build"
    fi
    herdr-app do layout.switch --name ar >/dev/null
    if [ -z "$current" ]; then
      "$build/release/herdr-nvim" app-install --source "$nvim" --tree nvim
      echo "$nvim" >"$build/app-installed"
    fi
  else
    echo "setup.sh: open the Herdr app and rerun to finish its setup" >&2
  fi
fi
