# Apply the theme on the second Ubuntu 26.04 PC

Use the merged Hyprland theme revision and the matching terminal-dotfiles
revision. Record the commit from each checkout with `git rev-parse HEAD`.
Keep the second machine's own monitor, wallpaper, and keyboard settings.

Back up the active configuration before applying the theme. Include Hyprland,
Waybar, Fuzzel, Mako, nwg-dock, GTK, and Ghostty. Save a copy of the interface
settings with `dconf dump /org/gnome/desktop/interface/`.

For a fresh Hyprland configuration with the desktop dependencies installed, run
`bash install.sh --config-only` from the Hyprland checkout. On a customized
desktop, first render the installer into a temporary home and compare the
result with the active files. The full installer replaces the shared Hyprland
and Waybar configs, so merge the theme changes into those files if you already
have custom bindings, autostarts, or modules.

```bash
preview=$(mktemp -d)
mkdir "$preview/home"
HOME="$preview/home" XDG_CONFIG_HOME="$preview/config" bash install.sh --config-only
```

The optional GTK3 stylesheet is at `theme/gtk-3.0/gtk.css`. Install it as
`~/.config/gtk-3.0/gtk.css` if you want the GitHub Dark colors layered over your
current GTK3 theme. Merge it with any existing GTK3 overrides.

For the matching interface icons, cursor, and font, install the Resolute
packages `papirus-icon-theme`, `bibata-cursor-theme`, and `fonts-inter`. Select
the themes as your normal desktop user.

```bash
gsettings set org.gnome.desktop.interface icon-theme Papirus-Dark
gsettings set org.gnome.desktop.interface cursor-theme Bibata-Modern-Classic
gsettings set org.gnome.desktop.interface font-name 'Inter 11'
hyprctl setcursor Bibata-Modern-Classic 24
```

To select Bibata at Hyprland startup, add `env = XCURSOR_THEME,Bibata-Modern-Classic`
and `env = XCURSOR_SIZE,24` to your machine's Hyprland overrides. Keep the
terminal and bar fonts from their respective configuration files.

For window-position sorting, follow the [optional Waybar patch instructions](waybar-window-order.md).
Apply the Ghostty colors separately through terminal-dotfiles in your normal
chezmoi workflow.

After applying, check the bar on each output, launch Fuzzel, and verify your
shortcuts and display modes. Restore the backed-up files and interface settings
if you need to revert. The installer also reports its own backup directory.
