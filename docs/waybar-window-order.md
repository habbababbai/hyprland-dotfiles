# Optional Waybar workspace icon ordering

The patch adds `workspace-taskbar.sort-by-position` to Waybar 0.15.0. It sorts
each workspace's window icons from left to right, then top to bottom. Waybar
checks for position changes every 400 ms and redraws only when the order changes.
The default installer continues to use Ubuntu's Waybar package.

## Build and enable it on Ubuntu 26.04

Build against the `0.15.0` tag
(`90b209add8937514d0a987aa842e701bd8f1232e`). Use the normal Waybar build
dependencies and keep tray, MPRIS, PulseAudio and UPower support enabled for this
desktop. The build was tested with Ubuntu 26.04 libraries.

```bash
dotfiles_dir=$PWD
git clone --branch 0.15.0 --depth 1 https://github.com/Alexays/Waybar.git waybar-src
git -C waybar-src apply "$dotfiles_dir/patches/waybar-window-order.patch"
meson setup waybar-src/build waybar-src --wrap-mode=nofallback \
    -Dtests=disabled -Dman-pages=disabled -Ddbusmenu-gtk=enabled \
    -Dmpris=enabled -Dpulseaudio=enabled -Dupower_glib=enabled
ninja -C waybar-src/build
install -D -m 755 waybar-src/build/waybar "$HOME/.local/bin/waybar-window-order"
```

The supplied Waybar config already contains `"sort-by-position": true`
inside `"workspace-taskbar"`. Ubuntu’s packaged Waybar ignores the custom
option and keeps its default taskbar order. To activate positional ordering, change
Hyprland's Waybar startup line to
`exec-once = ~/.local/bin/waybar-window-order` and start a fresh session.

To roll back, restore `exec-once = waybar`, remove the custom option and start a
fresh session. The packaged binary stays at `/usr/bin/waybar`.
