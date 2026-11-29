#!/usr/bin/env bash
set -euo pipefail

if (( EUID == 0 )); then
    printf 'Run this as your desktop user. The script calls sudo for installation.\n' >&2
    exit 1
fi

if command -v nwg-dock-hyprland >/dev/null; then
    printf 'nwg-dock-hyprland is already installed.\n'
    exit 0
fi

build_dir=$(mktemp -d)
trap 'rm -rf -- "$build_dir"' EXIT

git clone --depth 1 --branch v0.4.11 -- \
    https://github.com/nwg-piotr/nwg-dock-hyprland.git "$build_dir/source"

sudo apt-get --no-remove --no-upgrade install \
    build-essential golang-go pkg-config libgtk-3-dev libgtk-layer-shell-dev

cd -- "$build_dir/source"
make build
sudo install -d /usr/share/nwg-dock-hyprland
sudo cp -R -- images /usr/share/nwg-dock-hyprland/
sudo cp -- config/* /usr/share/nwg-dock-hyprland/
sudo install -m 0755 -D bin/nwg-dock-hyprland /usr/local/bin/nwg-dock-hyprland
printf '\nFrom Ghostty in Hyprland, launch the dock with:\n'
printf 'nwg-dock-hyprland -d -p bottom -a center -i 48 -mb 8 -c fuzzel\n'
