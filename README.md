# Hyprland desktop for Ubuntu

A GitHub Dark desktop with a floating Quickshell bar, integrated widgets and notifications, and an auto-hiding dock. You can also keep the default Waybar, GTK4 and Mako setup. See the [binding guide](BINDINGS.md) for keyboard controls.

## Quickshell

The bar and widgets have rounded, borderless surfaces. A light blue to orange-red gradient marks the focused window. Active controls use warm accents, and Spotify shows the current track in muted sage.

| Audio output and volume | Caffeinate timers |
| --- | --- |
| ![Audio panel beneath the floating bar with a volume slider and two output devices](docs/screenshots/quickshell-audio.png) | ![Caffeinate menu with the indefinite hold selected and an orange cup in the bar](docs/screenshots/quickshell-caffeinate.png) |

Select the speaker to change output or drag the volume slider. Right-click it to mute. In Tray, click an app or its ⋯ button to see the actions it publishes. Choose **Open application** for its default action. **Super+D** opens the launcher.

## Waybar screenshots

**Desktop**

![Hyprland desktop with Waybar and a dusk wallpaper](docs/screenshots/2026-12-05_19-07-11_2d29d29e.png)

**Application launcher**

![GTK application launcher showing a Ghostty search result](docs/screenshots/2026-12-05_19-07-31_e2ff211c.png)

**Spotify widget**

![Compact Spotify playback controls open beneath Waybar](docs/screenshots/2026-12-05_19-12-15_e1830067.png)

## Install

Use Ubuntu 26.04 LTS with the Universe repository enabled. The configuration was validated with Hyprland 0.53.3 and targets its hyprlang syntax.

Clone or copy this directory anywhere, then run as your desktop user.

```bash
bash install.sh
```

The installer uses APT for the desktop packages, builds the pinned dock release if the dock is missing, and backs up replaced configs under your config directory. Your existing Ghostty settings and Hyprland `local.conf` are preserved. Use `--config-only` if all dependencies are already installed.

Save your work and log out. Select **Hyprland** in the login-screen session menu and sign in.

### Enable Quickshell

After running the installer, provide Quickshell 0.3.2 with Hyprland, PipeWire, MPRIS, UPower, tray and notification support. The launcher checks `~/.local/opt/quickshell-0.3.2/bin/qs` and then `qs` on your session PATH. Install **FiraCode Nerd Font Mono** for the icons. The installer does not download Quickshell or the Nerd Font.

Run the following command and sign out and back in.

```bash
touch "${XDG_CONFIG_HOME:-$HOME/.config}/hypr/use-quickshell"
```

To return to Waybar and Mako, remove that marker and sign in again. The session also starts the fallback if Quickshell is missing or exits. The installed shell lives under `~/.local/share/hyprland-desktop/shell-quickshell`.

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

## Standalone Waybar widgets

The desktop ships GTK4 widgets for the existing Waybar controls, with Mako
continuing to show notifications. See [GTK widgets](modules/widgets-gtk/README.md)
and [bindings](BINDINGS.md#waybar-widgets). The package-install path installs
GTK4 layer-shell and its Python introspection bindings. With `--config-only`,
install those dependencies separately if they are missing.

The theme uses Hyprland window blur for GNOME Files, Image Viewer, and Settings
by applying 94% active and 90% inactive opacity. Fullscreen keeps 100% opacity.
The rule is in `config/hypr/desktop-ui.conf`.
