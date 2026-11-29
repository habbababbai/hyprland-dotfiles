#!/usr/bin/env bash
set -euo pipefail

repo_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
hypr_dir="${XDG_CONFIG_HOME:-"$HOME/.config"}/hypr"
config="$hypr_dir/hyprland.conf"
source_line='source = scrolling.conf'
repo_url=https://github.com/hyprwm/hyprland-plugins.git
plugin_rev=64b7c2dff7e5e1fcb4cb7e5db078947744070e1a
plugin_dir="$HOME/.local/share/hyprland-desktop/plugins"
plugin="$plugin_dir/hyprscrolling.so"
toshy="${XDG_CONFIG_HOME:-"$HOME/.config"}/toshy/toshy_config.py"

case "${1:-}" in
    ''|--toshy) ;;
    *) printf 'Usage: bash enable-scrolling.sh [--toshy]\n' >&2; exit 2 ;;
esac
if (( $# > 1 )); then
    printf 'Usage: bash enable-scrolling.sh [--toshy]\n' >&2
    exit 2
fi

if (( EUID == 0 )); then
    printf 'Run this as your desktop user in Hyprland.\n' >&2
    exit 1
fi

if ! running=$(hyprctl version); then
    printf 'Cannot reach Hyprland. Run this from a terminal in the active Hyprland session.\n' >&2
    exit 1
fi
if [[ "$running" != *dd220efe7b1e292415bd0ea7161f63df9c95bfd3* ]]; then
    printf 'This installer targets the Hyprland 0.53.3 Ubuntu build.\n' >&2
    exit 1
fi

if [[ ! -f "$config" || ! -w "$config" || ! -w "$hypr_dir" ]]; then
    printf 'Cannot update the Hyprland config at %s\n' "$config" >&2
    exit 1
fi

stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
candidate="$stage/toshy_config.py"

if [[ "${1:-}" == --toshy ]]; then
    if [[ ! -f "$toshy" || ! -w "$toshy" || -L "$toshy" ]]; then
        printf 'Cannot update the Toshy config at %s\n' "$toshy" >&2
        exit 1
    fi
    python3 "$repo_dir/scripts/toshy-scrolling.py" "$toshy" > "$candidate"
    systemctl --user is-active --quiet toshy-config.service
fi

if [[ $(pkg-config --modversion hyprland 2>/dev/null || true) != 0.53.3 ]]; then
    sudo apt-get --no-remove --no-upgrade install build-essential pkg-config git hyprland-dev
fi
if [[ $(pkg-config --modversion hyprland) != 0.53.3 ]]; then
    printf 'Expected Ubuntu Hyprland 0.53.3 development headers.\n' >&2
    exit 1
fi

if [[ $(hyprctl plugin list) != *hyprscrolling* ]]; then
    printf 'Building the pinned scrolling plugin against the installed Ubuntu headers.\n'
    git -C "$stage" init --quiet
    git -C "$stage" fetch --depth 1 "$repo_url" "$plugin_rev"
    git -C "$stage" checkout --quiet --detach FETCH_HEAD
    make -C "$stage/hyprscrolling" all
    install -D -m 755 -- "$stage/hyprscrolling/hyprscrolling.so" "$plugin"
    hyprctl plugin load "$plugin"
fi
if [[ $(hyprctl plugin list) != *hyprscrolling* ]]; then
    printf 'Hyprland did not load hyprscrolling. The layout config was not changed.\n' >&2
    exit 1
fi
if [[ ! -f "$plugin" ]]; then
    printf 'hyprscrolling was loaded by another installer. Unload it before using this installer.\n' >&2
    exit 1
fi

backup=$(mktemp -d -- "$hypr_dir/scrolling-backup.XXXXXX")
cp -a -- "$config" "$backup/"
if [[ -e "$hypr_dir/scrolling.conf" ]]; then
    cp -a -- "$hypr_dir/scrolling.conf" "$backup/"
fi
install -m 644 -- "$repo_dir/scrolling.conf" "$hypr_dir/scrolling.conf"
if ! grep -Fxq -- "$source_line" "$config"; then
    printf '\n%s\n' "$source_line" >> "$config"
fi
hyprctl reload
if [[ "${1:-}" == --toshy ]] && ! cmp -s -- "$toshy" "$candidate"; then
    cp -a -- "$toshy" "$backup/"
    cat -- "$candidate" > "$toshy"
    if ! systemctl --user restart toshy-config.service; then
        cp -a -- "$backup/toshy_config.py" "$toshy"
        systemctl --user restart toshy-config.service
        exit 1
    fi
fi
printf 'Scrolling enabled. Previous files are in %s\n' "$backup"
