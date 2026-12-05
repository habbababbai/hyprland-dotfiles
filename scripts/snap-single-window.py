#!/usr/bin/env python3
"""Snap a workspace's only tiled window to one half of its monitor."""

import argparse
import json
import re
import subprocess


TAG = "desktop-half-snap"


def query(command):
    return json.loads(subprocess.check_output(("hyprctl", "-j", command), timeout=1))


def dispatch(*commands):
    replies = subprocess.check_output(
        ("hyprctl", "--batch", "; ".join(f"dispatch {command}" for command in commands)),
        text=True,
        timeout=1,
    ).split()
    if replies != ["ok"] * len(commands):
        raise SystemExit("Hyprland could not place the window: " + " ".join(replies))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("placement", choices=("left", "right", "restore"))
    placement = parser.parse_args().placement

    window = query("activewindow")
    address = window.get("address", "")
    if not re.fullmatch(r"0x[0-9a-fA-F]+", address) or window.get("fullscreen"):
        return
    target = f"address:{address}"
    snapped = TAG in window.get("tags", ())
    if placement == "restore":
        if snapped:
            dispatch(f"settiled {target}", f"tagwindow -{TAG} {target}")
        return
    if window["floating"] and not snapped:
        return

    workspace_id = window["workspace"]["id"]
    if any(client["address"] != address and client["mapped"] and not client["hidden"]
           and not client["floating"] and client["workspace"]["id"] == workspace_id
           for client in query("clients")):
        return

    monitor = next((item for item in query("monitors") if item["id"] == window["monitor"]), None)
    if monitor is None:
        return
    width, height = monitor["width"], monitor["height"]
    if monitor["transform"] % 2:
        width, height = height, width
    left, top, right, bottom = monitor["reserved"]
    width = round(width / monitor["scale"]) - left - right
    height = round(height / monitor["scale"]) - top - bottom
    split = width // 2
    x = monitor["x"] + left
    y = monitor["y"] + top
    if placement == "right":
        x += split
        split = width - split

    dispatch(
        f"setfloating {target}",
        f"tagwindow +{TAG} {target}",
        f"resizewindowpixel exact {split} {height},{target}",
        f"movewindowpixel exact {x} {y},{target}",
    )


if __name__ == "__main__":
    main()
