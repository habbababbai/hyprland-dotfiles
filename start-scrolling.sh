#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == --autostart ]]; then
    # Leave time for the first frame and session applications to start.
    sleep 2
    for attempt in {1..10}; do
        monitors=$(hyprctl -j monitors 2>/dev/null) || monitors=
        if [[ "$monitors" == *'"name"'* ]]; then
            break
        fi
        if (( attempt == 10 )); then
            printf 'No active Hyprland display. Skipping scrolling autostart.\n' >&2
            exit 1
        fi
        sleep 1
    done
fi

if [[ $(hyprctl plugin list) != *hyprscrolling* ]]; then
    # Reload hooks only restore an already loaded plugin. Startup handles loading.
    if [[ "${1:-}" == --restore ]]; then
        exit 0
    fi
    hyprctl plugin load "$HOME/.local/share/hyprland-desktop/plugins/hyprscrolling.so"
    if [[ $(hyprctl plugin list) != *hyprscrolling* ]]; then
        printf 'Hyprland did not load the scrolling plugin.\n' >&2
        exit 1
    fi
    hyprctl reload
fi
hyprctl keyword general:layout scrolling
