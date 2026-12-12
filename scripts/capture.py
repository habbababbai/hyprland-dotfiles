#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import time
import uuid
from datetime import datetime
from pathlib import Path


def read(*command):
    return subprocess.check_output(command, text=True)


def run(*command):
    subprocess.run(command, check=True)


UNIT = "hyprland-capture.service"


def recording_state():
    result = subprocess.run(
        ["systemctl", "--user", "show", UNIT,
         "--property=ActiveState", "--property=ActiveEnterTimestampMonotonic"],
        capture_output=True,
        text=True,
        check=False,
    )
    fields = dict(line.split("=", 1) for line in result.stdout.splitlines() if "=" in line)
    return fields.get("ActiveState") in {"active", "activating", "deactivating"}, fields.get(
        "ActiveEnterTimestampMonotonic", "0")


def recording():
    active, _ = recording_state()
    return active


def status():
    active, started = recording_state()
    if not active:
        return {"text": "", "class": "idle", "alt": "idle",
                "tooltip": "Screenshot or record"}
    elapsed = max(0, (time.monotonic_ns() // 1_000 - int(started)) // 1_000_000) if (
        started.isdecimal() and int(started) > 0) else 0
    minutes, seconds = divmod(elapsed, 60)
    duration = f"{minutes}:{seconds:02d}"
    return {"text": f" {duration}", "class": "recording",
            "alt": "recording", "tooltip": f"Recording · {duration} · Click to stop"}


def notify(message):
    subprocess.run(["notify-send", "Screen Capture", message], check=False)


def target(scope, monitors, window, display):
    if scope == "Selection":
        result = subprocess.run(["slurp"], capture_output=True, text=True, check=False)
        geometry = result.stdout.strip()
        return ("-g", geometry) if result.returncode == 0 and geometry else None

    if scope == "Window":
        if not window or not window.get("mapped"):
            notify("Focus a window before opening the capture menu.")
            return None
        x, y = window["at"]
        width, height = window["size"]
        return ("-g", f"{x},{y} {width}x{height}")

    for monitor in monitors:
        if monitor["name"] == display or (not display and len(monitors) == 1):
            return ("-o", monitor["name"])
    return None


def destination(video):
    kind, fallback, extension = ("VIDEOS", "Videos", "mp4") if video else ("PICTURES", "Pictures", "png")
    directory = read("xdg-user-dir", kind).strip()
    folder = (Path(directory) if directory else Path.home() / fallback) / "Captures"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    return folder / f"{stamp}_{uuid.uuid4().hex[:8]}.{extension}"


def capture(action, display):
    if recording():
        if action == "Stop recording":
            run("systemctl", "--user", "stop", UNIT)
            notify("Recording saved in Videos/Captures.")
        return

    window = json.loads(read("hyprctl", "-j", "activewindow"))
    monitors = json.loads(read("hyprctl", "-j", "monitors"))
    scopes = ["Display", "Window", "Selection"]
    actions = [f"Screenshot · {scope}" for scope in scopes] + [f"Record · {scope}" for scope in scopes]
    if action not in actions:
        return
    index = actions.index(action)
    video = index >= len(scopes)
    options = target(scopes[index % len(scopes)], monitors, window, display)
    if options is None:
        return
    path = destination(video)
    time.sleep(0.25)

    if video:
        recorder = shutil.which("wf-recorder") or shutil.which(str(Path.home() / ".local/bin/wf-recorder"))
        if recorder is None:
            notify("Recording requires wf-recorder.")
            return
        run(
            "systemd-run", "--user", "--quiet", "--collect", "--unit", UNIT,
            "--service-type=exec", "--property=KillSignal=SIGINT",
            "--setenv", f'WAYLAND_DISPLAY={os.environ["WAYLAND_DISPLAY"]}',
            recorder, *options, "-f", str(path),
        )
    else:
        run("grim", *options, str(path))
        with path.open("rb") as image:
            subprocess.run(["wl-copy", "--type", "image/png"], stdin=image, check=True)
        notify(f"Copied to clipboard and saved to {path}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("action")
    parser.add_argument("--display")
    args = parser.parse_args()
    if args.action == "status":
        print(json.dumps(status()))
    else:
        try:
            capture(args.action, args.display)
        except (OSError, subprocess.CalledProcessError) as error:
            notify(f"Capture failed: {error}")
            raise SystemExit(1) from error
