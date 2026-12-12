# Third-party notices

The [MIT License](LICENSE) covers the original work in this repository. The upstream material and marks listed here retain their own terms.

## Configuration and artwork

- The standard workspace and mouse-binding patterns in [hyprland.conf](config/hypr/hyprland.conf) follow the [Hyprland example configuration](https://github.com/hyprwm/Hyprland/blob/v0.53.3/example/hyprland.conf). The upstream portions are copyright 2022–2025 vaxerski under the [BSD 3-Clause License](LICENSES/Hyprland-BSD-3-Clause.txt).
- Screenshots show [Quickshell](https://quickshell.org/) running under Hyprland. Ubuntu and its emblem are [Canonical trademarks](https://canonical.com/legal/intellectual-property-policy). The installer derives the menu mark from the system copy of Ubuntu artwork. Album artwork and wallpaper visible in screenshots belong to their respective owners.
- The screenshots and lock screen render glyphs from [Fira Code](https://github.com/tonsky/FiraCode) and [Nerd Fonts](https://github.com/ryanoasis/nerd-fonts). Font files are installed separately.

## Themes

The Ghostty configuration selects the **GitHub Dark** theme supplied by Ghostty. [Al Duncanson](https://github.com/alDuncanson/github-dark) created the palette, and [iTerm2 Color Schemes](https://github.com/mbadolato/iTerm2-Color-Schemes/blob/master/CREDITS.md) credits the original. Earlier revisions of this repository included the same Ghostty-format palette as `config/ghostty/themes/GitHub-Dark`. The upstream project uses [GPLv3](https://github.com/alDuncanson/github-dark/blob/main/LICENSE), whose [text](LICENSES/GPL-3.0.txt) is included for reference to that material.

## Installed dependencies

The installer obtains Ubuntu packages from APT. The shell, dock and optional scrolling installers build from pinned upstream sources. Those downloads retain their own licenses.

| Component | Source and license |
| --- | --- |
| Quickshell v0.3.2 | [Upstream source and licensing](https://github.com/quickshell-mirror/quickshell/tree/v0.3.2) |
| nwg-dock-hyprland v0.4.11 | [MIT, Piotr Miller](https://github.com/nwg-piotr/nwg-dock-hyprland/blob/v0.4.11/LICENSE) |
| Hyprscrolling | [BSD 3-Clause, Hypr Development, pinned plugin revision](https://github.com/hyprwm/hyprland-plugins/blob/64b7c2dff7e5e1fcb4cb7e5db078947744070e1a/LICENSE) |
| Toshy | [GPLv3, RedBearAK and contributors](https://github.com/RedBearAK/Toshy/blob/main/LICENSE). The optional keybinding helper edits an existing local Toshy configuration. |
| Ubuntu desktop wallpaper | The installer references the local `ubuntu-wallpapers` package when no image is provided. The [package’s notices](https://git.launchpad.net/ubuntu-wallpapers/tree/debian/copyright) cover that artwork. |

The desktop also uses [Hyprpaper](https://github.com/hyprwm/hyprpaper), [Hypridle](https://github.com/hyprwm/hypridle), [Hyprlock](https://github.com/hyprwm/hyprlock), and [Playerctl](https://github.com/altdesktop/playerctl). The clipboard and capture features use [wl-clipboard](https://github.com/bugaevc/wl-clipboard), [Cliphist](https://github.com/sentriz/cliphist), [grim](https://wayland.emersion.fr/grim/), [slurp](https://wayland.emersion.fr/slurp/), and [wf-recorder](https://github.com/ammen99/wf-recorder). Screen sharing uses [PipeWire](https://pipewire.org/), [WirePlumber](https://gitlab.freedesktop.org/pipewire/wireplumber), and the [Hyprland desktop portal](https://github.com/hyprwm/xdg-desktop-portal-hyprland).
