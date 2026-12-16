#!/usr/bin/env bash
set -euo pipefail
shopt -s nullglob

for tool in git stow; do
  if ! command -v "$tool" >/dev/null; then
    printf 'Missing %s. Setup requires Git and GNU Stow.\n' "$tool" >&2
    exit 1
  fi
done

repo_dir=$(git rev-parse --show-toplevel)

# shellcheck disable=SC1091
source "$repo_dir/.mise/agents.bash"

check_cursor_rule
stow_args=(--dir "$repo_dir" --target "$HOME" --restow home)
mode=${1:?expected preview, install or setup}
case $mode in
preview)
  stow --simulate --verbose "${stow_args[@]}"
  exit 0
  ;;
# A conflict must stop setup before pruning skills or installing tools.
install | setup) stow "${stow_args[@]}" ;;
*) exit 2 ;;
esac

sync_agents_skills
sync_claude_skills
sync_cursor_rule

herdr=herdr
if [[ $mode == setup ]]; then
  # Load the newly linked global config, not the repository's lazy check tools.
  mise -C "$HOME" install
  herdr=$(mise -C "$HOME" which herdr)
  if [[ $OSTYPE == darwin* ]]; then
    mise bootstrap --only files
  fi
fi

if command -v "$herdr" >/dev/null 2>&1 &&
  [[ -d "$HOME/.config/herdr/plugins" ]]; then
  for plugin_dir in "$HOME/.config/herdr/plugins"/*/; do
    [[ -f "$plugin_dir/herdr-plugin.toml" ]] || continue
    "$herdr" plugin link "$plugin_dir" --enabled >/dev/null
  done
fi

if [[ $OSTYPE == linux* ]] &&
  command -v systemctl >/dev/null 2>&1 &&
  [[ -n ${XDG_RUNTIME_DIR:-} && -S "$XDG_RUNTIME_DIR/bus" ]] &&
  systemctl --user show-environment >/dev/null 2>&1; then
  systemctl --user enable --now ssh-agent
fi

printf 'User configuration completed.\n'
