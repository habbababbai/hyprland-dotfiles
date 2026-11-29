#!/usr/bin/env python3
import json
import subprocess
import sys


def read(*command):
    return subprocess.check_output(command, text=True)


def run(*command):
    subprocess.run(command, check=True)


def choose(prompt, rows):
    result = subprocess.run(
        ["fuzzel", "--dmenu", "--index", "--prompt", prompt, "--width", "70"],
        input="\n".join(" ".join(row.split()) for row in rows) + "\n",
        text=True,
        capture_output=True,
        check=False,
    )
    index = result.stdout.strip()
    if result.returncode == 0 and index.isascii() and index.isdecimal():
        index = int(index)
        if index < len(rows):
            return index
    return None


def clients():
    return [client for client in json.loads(read("hyprctl", "-j", "clients")) if client["mapped"]]


def focus(client):
    run("hyprctl", "dispatch", "focuswindow", f'address:{client["address"]}')


def windows():
    monitors = {
        monitor["id"]: monitor["name"]
        for monitor in json.loads(read("hyprctl", "-j", "monitors"))
    }
    entries = sorted(
        clients(),
        key=lambda client: (client["monitor"], client["workspace"]["id"], client["class"].lower()),
    )
    if not entries:
        choose("Windows › ", ["No open windows"])
        return
    rows = [
        f'{monitors.get(client["monitor"], "?")} / {client["workspace"]["name"]}  '
        f'  {client["class"]} · {client["title"]}'
        for client in entries
    ]
    index = choose("Windows › ", rows)
    if index is not None:
        focus(entries[index])


def mail():
    for client in clients():
        if client["class"].lower() in {"thunderbird", "org.mozilla.thunderbird"}:
            focus(client)
            return
    run("hyprctl", "dispatch", "workspace", "name:mail")
    subprocess.Popen(["thunderbird"], start_new_session=True)


def audio_outputs():
    current = read("pactl", "get-default-sink").strip()
    sinks = json.loads(read("pactl", "--format=json", "list", "sinks"))
    if not sinks:
        choose("Audio output › ", ["No audio outputs"])
        return
    rows = [
        ("✓ " if sink["name"] == current else "") + sink["description"]
        for sink in sinks
    ]
    index = choose("Audio output › ", [*rows, "Open sound mixer"])
    if index == len(sinks):
        run("pavucontrol", "--tab=3")
    elif index is not None and sinks[index]["name"] != current:
        run("pactl", "set-default-sink", sinks[index]["name"])


def dnd_enabled():
    result = subprocess.run(["makoctl", "mode"], text=True, capture_output=True, check=False)
    return result.returncode == 0 and "do-not-disturb" in result.stdout.splitlines()


def notification_status():
    dnd = dnd_enabled()
    print(json.dumps({
        "text": "DND" if dnd else "♢",
        "class": "dnd" if dnd else "normal",
        "alt": "dnd" if dnd else "normal",
        "tooltip": "Notifications · Right click to toggle Do Not Disturb",
    }))


def notification_rows(method):
    result = read(
        "busctl", "--user", "--json=short", "call",
        "org.freedesktop.Notifications", "/fr/emersion/Mako", "fr.emersion.Mako", method,
    )
    return [
        " · ".join(
            str(item[key]["data"]).replace("\x00", "")
            for key in ("app-name", "summary", "body")
            if key in item and item[key]["data"]
        )
        for item in json.loads(result)["data"][0]
    ]


def notifications():
    rows = [
        "Turn Do Not Disturb off" if dnd_enabled() else "Turn Do Not Disturb on",
        "Dismiss all active notifications",
    ]
    try:
        active = notification_rows("ListNotifications")
        history = notification_rows("ListHistory")
    except subprocess.CalledProcessError:
        choose("Notifications › ", ["Notification history is unavailable"])
        return
    rows.extend(f"Active · {item}" for item in filter(None, active))
    rows.extend(f"Recent · {item}" for item in filter(None, history))
    if len(rows) == 2:
        rows.append("No notifications")
    action = choose("Notifications › ", rows)
    if action == 0:
        run("makoctl", "mode", "-t", "do-not-disturb")
    elif action == 1:
        run("makoctl", "dismiss", "--all")


def spotify():
    command = ("playerctl", "--player=spotify")
    try:
        status = read(*command, "status").strip()
        shuffle = read(*command, "shuffle").strip()
        repeat = read(*command, "loop").strip()
    except subprocess.CalledProcessError:
        choose("Spotify › ", ["Spotify playback is unavailable"])
        return

    actions = [
        ("Pause" if status == "Playing" else "Play", ("play-pause",)),
        ("Previous track", ("previous",)),
        ("Next track", ("next",)),
        ("Back 10 seconds", ("position", "10-")),
        ("Forward 10 seconds", ("position", "10+")),
        (f"Shuffle is {shuffle.lower()} · Toggle", ("shuffle", "Toggle")),
        ("Repeat off", ("loop", "None")),
        ("Repeat playlist", ("loop", "Playlist")),
        ("Repeat track", ("loop", "Track")),
    ]
    rows = [
        f"{label} (current)" if args == ("loop", repeat) else label
        for label, args in actions
    ]
    selected = choose("Spotify › ", rows)
    if selected is not None:
        try:
            run(*command, *actions[selected][1])
        except subprocess.CalledProcessError:
            run("notify-send", "Spotify", "That playback command is unavailable.")


def clear_clipboard():
    if choose("Clear clipboard history? ", ["Cancel", "Clear history"]) == 1:
        run("cliphist", "wipe")


if __name__ == "__main__":
    actions = {
        "windows": windows,
        "mail": mail,
        "spotify": spotify,
        "audio-outputs": audio_outputs,
        "notifications": notifications,
        "notification-status": notification_status,
        "clear-clipboard": clear_clipboard,
    }
    actions[sys.argv[1]]()
