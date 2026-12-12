# Hyprland desktop for Ubuntu

A GitHub Dark desktop with a floating Quickshell bar, a blue focus border and an auto-hiding dock.

![Hyprland with Ghostty showing Fastfetch, the Quickshell calendar and an open dock](docs/screenshots/desktop.png)

[Installation](#install-on-ubuntu-2604-lts) · [Keyboard shortcuts](BINDINGS.md) · [Personalization](#personalize)

| Application search · Super+Space | Files · Super+E |
| --- | --- |
| ![Quickshell search results for Files](docs/screenshots/launcher.png) | ![GNOME Files with the dark GTK theme and blue focus outline](docs/screenshots/files.png) |

<details>
<summary>More screenshots · audio, timers, Spotify, system menu and capture</summary>

| Audio | Caffeinate |
| --- | --- |
| ![Audio output menu with the active device and volume slider](docs/screenshots/quickshell-audio.png) | ![Caffeinate timers and the active orange cup on the bar](docs/screenshots/quickshell-caffeinate.png) |

| Spotify | System menu |
| --- | --- |
| ![Compact Spotify player with enlarged transport controls and a seek slider](docs/screenshots/quickshell-spotify.png) | ![Ubuntu system menu with settings and session actions](docs/screenshots/quickshell-system.png) |

**Super+F9** opens Capture. Choose a screenshot or recording, then select the display, window or area to capture.

![Capture panel with display, window and selection controls](docs/screenshots/quickshell-capture.png)

</details>

The screenshots use a custom wallpaper, pinned apps and a demo Fastfetch layout. The installer keeps your existing wallpaper when possible. Pass `--wallpaper IMAGE` to choose another.

## Install on Ubuntu 26.04 LTS

Enable Universe and install **FiraCode Nerd Font Mono** for the icons. Run the following command as your desktop user from a checkout of this repository.

```bash
bash install.sh
```

The installer uses APT for dependencies. It builds Quickshell 0.3.2 and nwg-dock-hyprland if missing. The Quickshell build uses private Qt headers. Rebuild against the installed Qt version after incompatible Qt updates. The configuration targets Hyprland 0.53.3.

If the dependencies are already installed, use `bash install.sh --config-only`. The installer requires a working `qs` on your session PATH or at `~/.local/opt/quickshell-0.3.2/bin/qs`. It validates the staged Hyprland configuration before replacing files and reports the backup directory. Existing Ghostty settings and `hypr/local.conf` are preserved.

Save your work, log out, and select **Hyprland** at login. Quickshell starts automatically. If you have custom startup commands, disable any other panel or notification daemon so only one process owns notifications.

## Everyday controls

- **Super+Space** or **Super+D** opens the launcher. **Alt+Tab** cycles through windows.
- Click the speaker to choose an output or drag the volume slider. Right-click to mute.
- Click the track title for Spotify controls. Middle-click toggles playback and right-click skips ahead.
- Click a tray entry or its ⋯ button to see app actions. Choose **Open application** for the default action.
- Click the bell for notification history. Right-click to toggle Do Not Disturb.

See the [binding guide](BINDINGS.md) and [Quickshell verification steps](modules/shell-quickshell/README.md). The installed shell and its helpers live under `~/.local/share/hyprland-desktop`.

## Personalize

- For a second machine and optional system-wide styling, see the [theme rollout guide](docs/theme-rollout.md).

- To bring the same wallpaper to another machine, copy the image separately and run `bash install.sh --wallpaper /path/to/image.jpg`. The dark Ubuntu wallpaper is the default. The installer keeps a private local copy of any image you choose.
- Hyprlock softly blurs the desktop wallpaper behind the clock, date, and password field. The lock screen and Quickshell share the Fira Code font family.
- Put monitor layout, scaling, and local key overrides in `${XDG_CONFIG_HOME:-$HOME/.config}/hypr/local.conf`. Use `hyprctl monitors all` to find your outputs.
- Dark-mode GTK 4 apps use the included GitHub Dark palette for toolbars, tabs, and sidebars. The stylesheet applies to dark GTK 4 apps in other sessions too.
- The included Ghostty config uses compact tabs in the title bar. For an existing Ghostty setup, merge these GTK appearance settings into your config.
- Slack, Discord, Thunderbird, Spotify, and VS Code are optional apps. Install them separately if you use their controls or shortcuts. Slack and Discord appear when their clients publish tray indicators. The Mail button opens or focuses Thunderbird.
- The included shortcuts run directly in Hyprland. Toshy mappings and machine-specific monitor assignments can be added locally.

## Optional scrolling layout

On Hyprland 0.53.3, run `bash enable-scrolling.sh` from an active Hyprland session. It builds the pinned upstream plugin if needed. At login, Hyprland starts in Dwindle and switches to scrolling once it sees an active display and loads the plugin. Config reloads restore scrolling when the plugin is loaded. To disable scrolling, remove the `source = scrolling.conf` line from your Hyprland config. Hyprland 0.54 and later ship a native scrolling layout.

## License

The original dotfiles, scripts, and artwork are available under the [MIT License](LICENSE). See [Third-party notices](THIRD_PARTY_NOTICES.md) for upstream credits and license terms.
