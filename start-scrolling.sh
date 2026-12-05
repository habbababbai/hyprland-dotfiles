#!/usr/bin/env bash
set -euo pipefail

if [[ "${1:-}" == --autostart ]]; then
    # Let the login transition settle before loading a compositor plugin.
    sleep 2
    previous=
    stable_samples=0
    for attempt in {1..12}; do
        monitors=$(hyprctl -j monitors 2>/dev/null | jq -ce '
            map(select(.dpmsStatus != false) | [.name, .width, .height, .refreshRate, .scale, .transform])
            | sort | select(length > 0)
        ' 2>/dev/null) || monitors=
        if [[ -n "$monitors" && "$monitors" == "$previous" ]]; then
            (( ++stable_samples ))
            if (( stable_samples == 2 )); then
                break
            fi
        else
            stable_samples=0
        fi
        previous=$monitors
        if (( attempt == 12 )); then
            printf 'Hyprland displays did not settle. Keeping the default layout.\n' >&2
            exit 0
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
