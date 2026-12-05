#!/usr/bin/env python3
"""Control the Hyprland Night Light schedule."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess


UNIT = "hyprland-night-light.service"
ZONEINFO = Path("/usr/share/zoneinfo")
USER_BINARY = Path.home() / ".local/share/hyprland-desktop/bin/wlsunset"


def coordinates():
    zone = Path("/etc/localtime").resolve().relative_to(ZONEINFO).as_posix()
    for line in (ZONEINFO / "zone.tab").read_text().splitlines():
        if line.startswith("#"):
            continue
        _, position, name, *_ = line.split("\t")
        if name == zone:
            latitude, longitude = re.findall(r"[+-]\d+", position)
            return decimal_degrees(latitude, 2), decimal_degrees(longitude, 3)
    raise ValueError(f"No solar coordinates for system timezone {zone}")


def decimal_degrees(coordinate, digits):
    sign = -1 if coordinate[0] == "-" else 1
    degrees = int(coordinate[1:digits + 1])
    minutes = int(coordinate[digits + 1:digits + 3])
    seconds = int(coordinate[digits + 3:] or 0)
    return f"{sign * (degrees + minutes / 60 + seconds / 3600):.2f}"


def active():
    return subprocess.run(
        ("systemctl", "--user", "is-active", "--quiet", UNIT), timeout=3,
    ).returncode == 0


def start(binary):
    if not binary:
        raise ValueError("Install wlsunset to enable Night Light")
    if not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") or not os.environ.get("WAYLAND_DISPLAY"):
        raise ValueError("Night Light must be started inside Hyprland")
    latitude, longitude = coordinates()
    subprocess.run(
        ("systemd-run", "--user", "--quiet", "--collect", f"--unit={UNIT}", "--property=Type=exec",
         f"--setenv=WAYLAND_DISPLAY={os.environ['WAYLAND_DISPLAY']}", binary,
         "-l", latitude, "-L", longitude, "-t", "4000", "-T", "6500"),
        check=True, timeout=5,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("start", "status", "toggle"))
    command = parser.parse_args().command
    binary = shutil.which("wlsunset") or (str(USER_BINARY) if os.access(USER_BINARY, os.X_OK) else None)
    running = active()
    if command == "status":
        if running:
            state, tooltip = "scheduled", "Night Light scheduled from sunset to sunrise\nClick to pause"
        elif binary:
            state, tooltip = "paused", "Night Light paused\nClick to resume the sunset schedule"
        else:
            state, tooltip = "unavailable", "Night Light requires wlsunset"
        print(json.dumps({"text": "☾", "class": state, "tooltip": tooltip}))
    elif command == "toggle" and running:
        subprocess.run(("systemctl", "--user", "stop", UNIT), check=True, timeout=5)
    elif not running:
        start(binary)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        raise SystemExit(f"Night Light: {error}") from None
