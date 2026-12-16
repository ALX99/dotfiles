# dotfiles

this is my personal dotfiles repo. mostly a place to keep the config i use
across machines, but there are a few aliases and scripts in here that might be
useful to you as well.

## First setup

Start with Git, Bash, GNU Stow and mise on your PATH. Keep the checkout in
place: the links in your home directory point back to it.

```sh
git clone https://github.com/ALX99/dotfiles.git ~/dotfiles
cd ~/dotfiles
# Review mise.toml and .mise/ before trusting the checkout.
mise trust
mise run preview
```

`preview` checks for an unmanaged Cursor rule and simulates Stow. Back up and
move aside conflicting files you want the repo to manage, then preview again.
It doesn't simulate skill links, Herdr plugins or services.

Choose one setup command:

```sh
mise run setup                    # shared tools
MISE_ENV=personal mise run setup  # shared + personal tools
```

Setup links `home/` into `$HOME`, syncs skills, generates the Cursor rule,
then installs tools from the newly linked global mise config. It enables Herdr
plugins, installs the Colemak-DH layout on macOS, and enables the SSH agent
when a Linux user systemd session is available. Restart your shell afterward.
Keep `MISE_ENV=personal` set in shells that should use the personal tools.

After pulling, rerun setup for tool changes or use `mise run install` to
refresh links and integrations without installing tools or the keyboard layout.
Unmanaged skills are preserved. To preview the macOS layout separately, run
`mise bootstrap --only files --dry-run`.

## Checks

Run `mise run check` for shell linting. To test the installer and Herdr Git
plugin in temporary directories, run `python3 -B -m unittest discover -s tests`
with Git and GNU Stow installed.

## Herdr Git status

Startup only fetches upstream refs. Switching to a workspace fetches and then
fast-forwards its checkout if it is clean and strictly behind its upstream.
Automatic updates never rebase. Use the workspace action **Update checkout
from upstream** to fast-forward or rebase manually. If a rebase conflicts,
Git leaves it for you to resolve or abort.

## Pi settings

`home/.pi/agent/settings.json` installs to `~/.pi/agent/settings.json` through
`mise run install` (the Stow `home` package). Before the first install, back up
and move aside any existing regular settings file; Stow will not overwrite it.
Pi settings edits also update this tracked file through the symlink.
Extensions and other Pi resources are managed separately in the pi-lot repository.

## skills

i like to keep things fairly minimal. if you are interested in my skills,
check them out in the [skills directory](home/.agents/skills/) or run
`npx skills add ALX99/dotfiles --list`.

## software i like

- distro: [arch](https://archlinux.org/)
- compositor: [hyprland](https://hypr.land/)
- agent harness: [pi](https://pi.dev/)
- browser: [brave](https://brave.com/)
- editor: [neovim](https://neovim.io/)
- terminal emulator: [ghostty](https://ghostty.org/)
- shell: [bash](https://www.gnu.org/software/bash/)

## pictures

![preview](./preview.png)

## keyboard

[colemak dh](https://colemakmods.github.io/mod-dh/) is nice

![keyboard](./keyboard.png)

## map

for reference, here's roughly what's in here:

- [.bash_profile](https://github.com/ALX99/dotfiles/blob/master/home/.bash_profile)
      - Generic profile
- [.bashrc](https://github.com/ALX99/dotfiles/blob/master/home/.bashrc)
      - Bashrc
- [.bashrc.d/](https://github.com/ALX99/dotfiles/tree/master/home/.bashrc.d)
      - Bashrc includes
- [.aliasrc](https://github.com/ALX99/dotfiles/blob/master/home/.aliasrc)
      - Aliases
- [bin/](https://github.com/ALX99/dotfiles/tree/master/home/.local/bin)
      - Shell scripts
- [.config/](https://github.com/ALX99/dotfiles/tree/master/home/.config)
      - Program configs
- [.config/nvim](https://github.com/ALX99/dotfiles/tree/master/home/.config/nvim)
      - Neovim config
- [skills/](https://github.com/ALX99/dotfiles/tree/master/home/.agents/skills)
      - Agent skills
- [misc/](https://github.com/ALX99/dotfiles/tree/master/misc)
      - Keyboard layouts and generated theme assets
