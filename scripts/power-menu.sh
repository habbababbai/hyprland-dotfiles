#!/usr/bin/env bash
set -euo pipefail

show_menu() {
    local prompt=$1
    shift
    printf '%s\n' "$@" | fuzzel --dmenu --prompt "$prompt" --lines "$#"
}

confirm() {
    local selection
    selection=$(show_menu "$1? " 'Cancel' "$1") && [[ $selection == "$1" ]]
}

choice=$(show_menu 'Power › ' 'Lock' 'Suspend' 'Log out' 'Restart' 'Power off') || exit 0
case "$choice" in
    Lock)
        loginctl lock-session
        ;;
    Suspend)
        systemctl suspend
        ;;
    'Log out')
        if confirm 'Log out'; then
            hyprctl dispatch exit
        fi
        ;;
    Restart)
        if confirm 'Restart'; then
            systemctl reboot
        fi
        ;;
    'Power off')
        if confirm 'Power off'; then
            systemctl poweroff
        fi
        ;;
esac
