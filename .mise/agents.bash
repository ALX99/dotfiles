#!/usr/bin/env bash
# Sourced by the installer. Check ownership before Stow changes anything.
# shellcheck disable=SC2154
repo_skills="$repo_dir/home/.agents/skills"

is_repo_managed_link() {
  local link=$1 target
  [[ -L $link ]] || return 1
  target=$(readlink "$link") || return 1
  [[ ${target%/} == "$repo_skills/${link##*/}" ]]
}

sync_agents_skills() {
  local agents_dir="$HOME/.agents/skills"
  mkdir -p "$agents_dir"

  local link skill_dir skill_name
  for link in "$agents_dir"/*; do
    if is_repo_managed_link "$link" && [[ ! -d "$repo_skills/${link##*/}" ]]; then
      printf 'Removing stale repo skill link: %s -> %s\n' "$link" "$(readlink "$link")"
      rm -f "$link"
    fi
  done

  for skill_dir in "$repo_skills"/*/; do
    skill_name=$(basename "$skill_dir")
    link="$agents_dir/$skill_name"
    if is_repo_managed_link "$link"; then
      continue
    fi
    if [[ -e $link || -L $link ]]; then
      printf 'Skipping unmanaged agent skill: %s\n' "$link" >&2
      continue
    fi
    printf 'Linking: %s -> %s\n' "$link" "$skill_dir"
    ln -s "$skill_dir" "$link"
  done
}

sync_claude_skills() {
  local agents_dir="$HOME/.agents/skills" claude_dir="$HOME/.claude/skills"
  mkdir -p "$claude_dir"

  local link name target src src_name link_path link_target
  for link in "$claude_dir"/*; do
    [[ -L $link ]] || continue
    name=${link##*/}
    target=$(readlink "$link")
    if { is_repo_managed_link "$link" && [[ ! -d "$repo_skills/$name" ]]; } ||
      [[ $target == "../../.agents/skills/$name" && ! -e "$agents_dir/$name" ]]; then
      printf 'Removing stale Claude skill link: %s -> %s\n' "$link" "$target"
      rm -f "$link"
    fi
  done

  # Mirror every agents skill; never replace real entries owned by other tools.
  for src in "$agents_dir"/*; do
    [[ -d $src ]] || continue
    src_name=$(basename "$src")
    link_path="$claude_dir/$src_name"
    link_target="../../.agents/skills/$src_name"
    if [[ -L $link_path && $(readlink "$link_path") == "$link_target" ]]; then
      continue
    fi
    if [[ -e $link_path || -L $link_path ]]; then
      printf 'Skipping existing Claude path (not a stale link): %s\n' "$link_path"
      continue
    fi
    printf 'Linking: %s -> %s\n' "$link_path" "$link_target"
    ln -s "$link_target" "$link_path"
  done
}

cursor_dir="$HOME/.cursor/rules"
cursor_rule="$cursor_dir/general.mdc"
cursor_marker='<!-- Managed by dotfiles -->'
legacy_marker='<!-- Managed by dotfiles: mise run install -->'

check_cursor_rule() {
  if [[ -e $cursor_rule || -L $cursor_rule ]]; then
    if [[ -L $cursor_rule || ! -f $cursor_rule ]] || ! grep -Fxq -e "$cursor_marker" -e "$legacy_marker" "$cursor_rule"; then
      printf 'Refusing to overwrite unmanaged Cursor rule: %s\n' "$cursor_rule" >&2
      return 1
    fi
  fi
}

sync_cursor_rule() {
  local tmp
  check_cursor_rule
  mkdir -p "$cursor_dir"
  tmp=$(mktemp "$cursor_dir/.general.mdc.XXXXXX")
  if ! {
    printf '%s\n' '---' 'alwaysApply: true' '---' '' "$cursor_marker"
    cat "$repo_dir/home/.agents/AGENTS.md"
  } >"$tmp"; then
    rm -f "$tmp"
    return 1
  fi
  mv -f "$tmp" "$cursor_rule"
}
