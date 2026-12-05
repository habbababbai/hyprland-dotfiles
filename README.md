# Hyprland desktop for Ubuntu

A GitHub Dark desktop for Ubuntu 26.04 LTS with Hyprland, a full-width Waybar, Fuzzel menus, Mako notifications, and an auto-hiding dock. See the [binding guide](BINDINGS.md) for keyboard and bar controls.

## Screenshots

**Desktop** · The white Ubuntu menu, window switcher, and workspaces sit at the left of Waybar. The focused Ghostty window shows the blue-to-purple border.

![GitHub Dark Hyprland desktop with a full-width Waybar and a demo Ghostty window](docs/screenshots/desktop.png)

**Power menu** · The Ubuntu button opens the themed Fuzzel menu for session actions.

![GitHub Dark Fuzzel menu showing Lock, Suspend, Log out, Restart, and Power off](docs/screenshots/power-menu.png)

## Install

Use Ubuntu 26.04 LTS with the Universe repository enabled. The configuration was validated with Hyprland 0.53.3 and targets its hyprlang syntax.

Clone or copy this directory anywhere, then run as your desktop user.

```bash
bash install.sh
```

The installer uses APT for the desktop packages, builds the pinned dock release if the dock is missing, and backs up replaced configs under your config directory. Your existing Ghostty settings and Hyprland `local.conf` are preserved. Use `--config-only` if all dependencies are already installed.

Save your work and log out. Select **Hyprland** in the login-screen session menu and sign in.

## Personalize

- For a second machine and optional system-wide styling, see the [theme rollout guide](docs/theme-rollout.md).

- To make workspace icons follow window positions, see the [optional Waybar patch](docs/waybar-window-order.md).

- To bring the same wallpaper to another machine, copy the image separately and run `bash install.sh --wallpaper /path/to/image.jpg`. The dark Ubuntu wallpaper is the default. The installer keeps a private local copy of any image you choose.
- Hyprlock softly blurs the desktop wallpaper behind the clock, date, and password field. The lock screen, Waybar, Fuzzel, and notifications use Fira Code, with Nerd Font glyphs when available.
- Put monitor layout, scaling, and local key overrides in `${XDG_CONFIG_HOME:-$HOME/.config}/hypr/local.conf`. Use `hyprctl monitors all` to find your outputs.
- Dark-mode GTK 4 apps use the included GitHub Dark palette for toolbars, tabs, and sidebars. The stylesheet applies to dark GTK 4 apps in other sessions too.
- The included Ghostty config uses compact tabs in the title bar. For an existing Ghostty setup, merge these GTK appearance settings into your config.
- Slack, Discord, Thunderbird, Spotify, and VS Code are optional apps. Install them separately if you use their controls or shortcuts. Slack and Discord appear when their clients publish tray indicators. The Mail button opens or focuses Thunderbird.
- The included shortcuts run directly in Hyprland. Toshy mappings and machine-specific monitor assignments can be added locally.

## Optional scrolling layout

On Hyprland 0.53.3, run `bash enable-scrolling.sh` from an active Hyprland session. It builds the pinned upstream plugin if needed. At login, Hyprland starts in Dwindle and switches to scrolling once it sees an active display and loads the plugin. Config reloads restore scrolling when the plugin is loaded. To disable scrolling, remove the `source = scrolling.conf` line from your Hyprland config. Hyprland 0.54 and later ship a native scrolling layout.

## License

The original dotfiles, scripts, and artwork are available under the [MIT License](LICENSE). See [Third-party notices](THIRD_PARTY_NOTICES.md) for upstream credits and license terms.
