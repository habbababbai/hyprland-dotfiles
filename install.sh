#!/usr/bin/env bash
set -euo pipefail

repo_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
config_dir=${XDG_CONFIG_HOME:-"$HOME/.config"}
desktop_data="$HOME/.local/share/hyprland-desktop"
scripts_dir="$desktop_data/scripts"
install_packages=true
default_wallpaper=/usr/share/backgrounds/Resolute_Raccoon_Wallpaper_Dimmed_3840x2160.png
wallpaper=

usage() {
    printf 'Usage: bash install.sh [--wallpaper IMAGE] [--config-only]\n'
}

while (( $# )); do
    case "$1" in
        --wallpaper)
            [[ $# -ge 2 && -f "$2" ]] || { usage >&2; exit 2; }
            wallpaper=$(realpath -- "$2")
            shift 2
            ;;
        --config-only)
            install_packages=false
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            usage >&2
            exit 2
            ;;
    esac
done

if (( EUID == 0 )); then
    printf 'Run as your desktop user. The installer uses sudo for packages.\n' >&2
    exit 1
fi

if "$install_packages"; then
    sudo apt-get --no-remove --no-upgrade install \
        hyprland hyprland-qtutils xdg-desktop-portal-hyprland xdg-desktop-portal-gtk \
        hyprpaper hypridle hyprlock wlsunset policykit-1-gnome \
        network-manager-applet blueman cliphist pavucontrol pulseaudio-utils \
        pipewire-bin wireplumber wl-clipboard grim slurp wf-recorder xdg-user-dirs libnotify-bin playerctl ghostty nautilus \
        ubuntu-wallpapers fonts-font-awesome fonts-firacode git python3 \
        python3-gi gir1.2-gdkpixbuf-2.0 \
        gnome-control-center libglib2.0-bin libgtk-3-bin \
        qt6-wayland qt6-svg-plugins qml6-module-qtqml qml6-module-qtqml-models \
        qml6-module-qtqml-workerscript qml6-module-qtquick qml6-module-qtquick-layouts \
        qml6-module-qtquick-controls qml6-module-qtquick-templates qml6-module-qtquick-window
    bash "$repo_dir/install-quickshell.sh"
    bash "$repo_dir/install-dock.sh"
fi

qs="$HOME/.local/opt/quickshell-0.3.2/bin/qs"
if [[ ! -x "$qs" ]]; then
    qs=$(command -v qs) || { echo "Install Quickshell before using --config-only." >&2; exit 1; }
fi
"$qs" --version
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cp -R -- "$repo_dir/config/." "$stage/"
if [[ -f "$config_dir/hypr/local.conf" ]]; then
    cp -- "$config_dir/hypr/local.conf" "$stage/hypr/local.conf"
fi
if [[ -n "$wallpaper" ]]; then
    cp -- "$wallpaper" "$stage/hypr/wallpaper"
fi
python3 - "$wallpaper" "$default_wallpaper" "$config_dir/hypr" "$stage/hypr" <<'PY'
from pathlib import Path
import re
import sys


def configured_wallpaper(config):
    if not config.is_file():
        return None

    blocks = re.findall(r"^\s*wallpaper\s*\{([^{}]*)\}", config.read_text(), re.MULTILINE)
    if len(blocks) != 1:
        return None

    values = {}
    for line in blocks[0].splitlines():
        key, separator, value = line.partition("=")
        if separator:
            values[key.strip()] = value.strip()
    if values.get("monitor") or not values.get("path"):
        return None

    image = Path(values["path"]).expanduser()
    if image.is_absolute() and image.is_file():
        return image
    return None


requested, default, installed, staged = sys.argv[1:]
installed = Path(installed)
managed = installed / "wallpaper"
if requested:
    wallpaper = managed
else:
    wallpaper = configured_wallpaper(installed / "hyprpaper.conf")
    if wallpaper is None:
        wallpaper = managed if managed.is_file() else Path(default)

for filename in ("hyprpaper.conf", "hyprlock.conf"):
    config = Path(staged) / filename
    config.write_text(config.read_text().replace("@WALLPAPER@", str(wallpaper)))
PY

python3 - "$stage/hypr/desktop.svg" <<'RENDER_LOGO'
import sys
from xml.etree import ElementTree

# Derive the monochrome mark from Ubuntu's installed artwork.
svg_namespace = "http://www.w3.org/2000/svg"
ElementTree.register_namespace("", svg_namespace)
logo = ElementTree.parse("/usr/share/pixmaps/ubuntu-logo.svg")
root = logo.getroot()
background = root.find(f"{{{svg_namespace}}}rect")
if background is not None:
    root.remove(background)
logo.write(sys.argv[1], encoding="utf-8")
RENDER_LOGO

Hyprland --verify-config -c "$stage/hypr/hyprland.conf"

mkdir -p -- "$config_dir"
backup=$(mktemp -d -- "$config_dir/hyprland-backup.XXXXXX")
printf 'Backing up replaced configs to %s\n' "$backup"
while IFS= read -r -d '' staged_file; do
    file=${staged_file#"$stage/"}
    target="$config_dir/$file"
    if [[ -e "$target" || -L "$target" ]]; then
        if [[ "$file" == ghostty/* || "$file" == hypr/local.conf ]] || cmp -s -- "$staged_file" "$target"; then
            continue
        fi
        mkdir -p -- "$backup/$(dirname -- "$file")"
        cp -a -- "$target" "$backup/$file"
    fi
    install -D -m 644 -- "$staged_file" "$target"
done < <(find "$stage" -type f -print0)

install -d -- "$scripts_dir"
install -m 755 -- "$repo_dir"/scripts/* "$scripts_dir/"
shell_dir="$desktop_data/modules/shell-quickshell/config/quickshell/hyprland-desktop"
install -d -- "$shell_dir"
src="$repo_dir/modules/shell-quickshell/config/quickshell/hyprland-desktop"
install -m 644 -- "$src"/*.qml "$src"/*.py "$src/qmldir" "$shell_dir/"
printf 'Save your work, log out, and select Hyprland at the login screen.\n'
