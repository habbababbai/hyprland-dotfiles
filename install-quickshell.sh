#!/usr/bin/env bash
set -euo pipefail

prefix="$HOME/.local/opt/quickshell-0.3.2"
if [[ -x "$prefix/bin/qs" ]] || command -v qs >/dev/null; then
    exit 0
fi
if (( EUID == 0 )); then
    echo "Build Quickshell as your desktop user." >&2
    exit 1
fi

sudo apt-get --no-remove --no-upgrade install \
    git build-essential cmake ninja-build pkg-config \
    libdrm-dev libwayland-dev libwayland-bin wayland-protocols \
    qt6-base-private-dev qt6-declarative-private-dev qt6-wayland-private-dev \
    qt6-shadertools-dev qt6-svg-dev spirv-tools libcli11-dev libjemalloc-dev \
    libpipewire-0.3-dev

work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
git clone --branch v0.3.2 --depth 1 -- \
    https://github.com/quickshell-mirror/quickshell.git "$work/src"
test "$(git -C "$work/src" rev-parse HEAD)" = 4f508be500dea6e5732cc3d50382a0048b17e7b1
cmake -GNinja -S "$work/src" -B "$work/build" \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" \
    -DCRASH_HANDLER=OFF -DX11=OFF -DI3=OFF \
    -DSERVICE_PAM=OFF -DSERVICE_POLKIT=OFF -DSERVICE_GREETD=OFF \
    -DWAYLAND_SESSION_LOCK=OFF -DSCREENCOPY=OFF
cmake --build "$work/build" --parallel "${CMAKE_BUILD_PARALLEL_LEVEL:-4}"
cmake --install "$work/build"
"$prefix/bin/qs" --version
# Make the application ID discoverable by desktop portals at the user prefix.
entry="${XDG_DATA_HOME:-$HOME/.local/share}/applications/org.quickshell.desktop"
if [[ ! -e "$entry" ]]; then
    install -Dm644 "$prefix/share/applications/org.quickshell.desktop" "$entry"
fi
