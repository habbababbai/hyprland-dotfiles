#!/usr/bin/env bash
set -euo pipefail

repo_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
config_dir=${XDG_CONFIG_HOME:-"$HOME/.config"}
scripts_dir="$HOME/.local/share/hyprland-desktop/scripts"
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
        hyprpaper hypridle hyprlock waybar fuzzel mako-notifier policykit-1-gnome \
        network-manager-applet blueman cliphist nwg-clipman pavucontrol pulseaudio-utils \
        pipewire-bin wireplumber wl-clipboard grim slurp wf-recorder xdg-user-dirs libnotify-bin playerctl ghostty nautilus \
        ubuntu-wallpapers fonts-font-awesome fonts-firacode git python3
    bash "$repo_dir/install-dock.sh"
fi

stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
cp -R -- "$repo_dir/config/." "$stage/"
if [[ -f "$config_dir/hypr/local.conf" ]]; then
    cp -- "$config_dir/hypr/local.conf" "$stage/hypr/local.conf"
fi
if [[ -n "$wallpaper" ]]; then
    cp -- "$wallpaper" "$stage/hypr/wallpaper"
    wallpaper="$config_dir/hypr/wallpaper"
elif [[ -f "$config_dir/hypr/wallpaper" ]]; then
    wallpaper="$config_dir/hypr/wallpaper"
else
    wallpaper="$default_wallpaper"
fi
python3 - "$wallpaper" "$config_dir/hypr/lock-wallpaper.jpg" "$stage/hypr" <<'PY'
from pathlib import Path
import sys

wallpaper, lock_wallpaper, hypr_dir = sys.argv[1:]
for filename, placeholder, image in (
    ("hyprpaper.conf", "@WALLPAPER@", wallpaper),
    ("hyprlock.conf", "@LOCK_WALLPAPER@", lock_wallpaper),
):
    config = Path(hypr_dir) / filename
    config.write_text(config.read_text().replace(placeholder, image))
PY

python3 - "$stage/waybar/config.jsonc" "$config_dir/waybar/icons" <<'RENDER_WAYBAR'
import json
from pathlib import Path
import sys

config = Path(sys.argv[1])
path = json.dumps(str(Path(sys.argv[2]).absolute()))[1:-1]
config.write_text(config.read_text().replace("@WAYBAR_ICONS@", path))
RENDER_WAYBAR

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
printf 'Save your work, log out, and select Hyprland at the login screen.\n'
