---
name: env-config
description: Use when changing this user's dotfiles, mise tools or profiles, shell environment, host setup, or shared agent skills. Identifies which files to edit and how to verify changes without installing anything.
---

# Environment configuration

Edit sources in `~/dotfiles`. Stow maps `home/` to `~/` without folding directories. Preserve tracked symlinks. Changes to already-linked files are live on disk; new paths may need linking.

## Choose the source

| Change | Path relative to `~/dotfiles` |
| --- | --- |
| Runtime tools, mise settings, shared environment | `home/.config/mise/config.toml` |
| Runtime tools for personal machines | `home/.config/mise/mise.personal.toml` |
| Host provisioning (currently directories and files) | `mise.toml` under `[bootstrap.*]` |
| Repo-only tools and aggregate tasks | `mise.toml` under `[tools]` and `[tasks.*]` |
| Task scripts | `.mise/tasks/`, `.mise/install.bash` and `.mise/agents.bash` |
| Login PATH, XDG paths, default programs | `home/.bash_profile` |
| Interactive shell setup and helpers | `home/.bashrc` and `home/.bashrc.d/` |
| User commands and app configuration | `home/.local/bin/` and `home/.config/` |

## Check mise scope before editing

Run `printf 'MISE_ENV=%s\n' "${MISE_ENV:-<unset>}"` and `mise config ls` in the directory where the tool will run. Compare with `(cd ~ && mise config ls)` to distinguish global configuration from project overrides. The repo's root `mise.toml` does **not** configure tools everywhere.

`MISE_ENV` selects `mise.<profile>.toml` alongside the shared config. Only the global `personal` profile is currently tracked. A profile applies to every machine using it, not just this host.

Agent shells may skip `~/.bashrc`, which sources private `~/.privrc`. If the intended profile is known, check it explicitly (e.g. `MISE_ENV=personal mise config ls`). Otherwise ask if scope matters. Don't read or source private files, dump the environment, or infer the profile from the OS.

Interactive Bash activates mise hooks; noninteractive login shells use shims. For unattended defaults, opt in per command with `BASH_ENV="$HOME/.bashrc.d/noninteractive.bash" bash -c '…'`. Never export `BASH_ENV` session-wide.

## Agent configuration

- Shared skills: `home/.agents/skills/<name>/SKILL.md`. The install task links skill directories into `~/.agents/skills/` and mirrors those skills into `~/.claude/skills/`. Edit the source, not the mirrors.
- Shared instructions: `home/.agents/AGENTS.md`. Claude and Codex use symlinks; the install task generates `~/.cursor/rules/general.mdc`.
- Pi settings: `home/.pi/agent/settings.json`. Pi-specific extensions and resources belong in the separate pi-lot repo.

## Verify without applying

- Check tool resolution with `mise ls <tool>` in the target directory. Preview links with `mise run preview` and macOS provisioning with `mise bootstrap --only files --dry-run` from `~/dotfiles`.
- For shell changes, run `mise run shell:check` from the repo root if the check tools are installed. Repo tools are lazy and may install on first use.
- Ask before installing tools, applying `mise bootstrap`, or running `mise run install` or `mise run setup`. Setup also installs global tools and applies macOS file provisioning. The install task restows `home/`, prunes stale managed skill links, regenerates the Cursor rule, and may enable Herdr plugins or the Linux user SSH agent.
