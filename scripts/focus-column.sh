#!/usr/bin/env bash
set -euo pipefail

direction=$1
if [[ $(hyprctl -j getoption general:layout | jq -r .str) != scrolling ]]; then
    exec hyprctl dispatch movefocus "$direction"
fi

active=$(hyprctl -j activewindow)
if jq -e '.floating == true or .fullscreen > 0' <<< "$active" >/dev/null; then
    exec hyprctl dispatch movefocus "$direction"
fi

# The plugin's focus action wraps at either edge. Only call it when
# the active workspace has a tiled column in the requested direction.
if hyprctl -j clients | jq -e --argjson active "$active" --arg direction "$direction" '
    any(.[]; .mapped and (.hidden | not) and (.floating | not)
        and .workspace.id == $active.workspace.id
        and (if $direction == "r" then .at[0] > $active.at[0]
             else .at[0] < $active.at[0] end))
' >/dev/null; then
    exec hyprctl dispatch layoutmsg "focus $direction"
fi
