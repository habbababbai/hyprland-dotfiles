# Quickshell desktop

Hyprland starts `scripts/desktop-shell start` once per session. The same script routes keyboard and dock actions to that instance. The bar, notification server and widget panels share one process. The launcher and media panel use the desktop entries and MPRIS services published by local apps.

## Check a checkout

Run these commands from the repository root with Quickshell installed. They stage the files in a temporary home without touching the live desktop.

```bash
preview=$(mktemp -d)
PATH="$HOME/.local/opt/quickshell-0.3.2/bin:$PATH" \
    HOME="$preview" XDG_CONFIG_HOME="$preview/.config" bash install.sh --config-only
```

With Qt Quick Test installed, exercise slider dragging and delayed audio feedback.

```bash
QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software \
    /usr/lib/qt6/bin/qmltestrunner -input modules/shell-quickshell/tests
```

## Check a running session

The following commands query the installed instance without launching another notification server.

```bash
root="$HOME/.local/share/hyprland-desktop"
cfg="$root/modules/shell-quickshell/config/quickshell/hyprland-desktop/shell.qml"
qs="$HOME/.local/opt/quickshell-0.3.2/bin/qs"
if [ ! -x "$qs" ]; then qs=$(command -v qs); fi
"$qs" -p "$cfg" ipc call notifications status
"$qs" -p "$cfg" ipc call caffeine status
"$qs" -p "$cfg" ipc call media status
hyprctl configerrors
```
