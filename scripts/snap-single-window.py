#!/usr/bin/env python3
"""Snap and resize a workspace's only tiled window."""

import argparse
import json
import re
import subprocess


TAG = "desktop-half-snap"
MOVE_FALLBACKS = {
    "left": "layoutmsg movewindowto l",
    "right": "layoutmsg movewindowto r",
    "taller": "movewindow u",
    "shorter": "movewindow d",
}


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
    parser.add_argument("placement", choices=(*MOVE_FALLBACKS, "restore"))
    parser.add_argument("--move-if-unavailable", action="store_true",
                        help="use the original move action when snapping or resizing does not apply")
    options = parser.parse_args()
    placement = options.placement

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
    resize = placement in ("taller", "shorter")
    if resize:
        if not (snapped and window["floating"]):
            if options.move_if_unavailable:
                dispatch(MOVE_FALLBACKS[placement])
            return
    else:
        workspace_id = window["workspace"]["id"]
        has_other_tiles = any(
            client["address"] != address and client["mapped"] and not client["hidden"]
            and not client["floating"] and client["workspace"]["id"] == workspace_id
            for client in query("clients")
        )
        if has_other_tiles or (window["floating"] and not snapped):
            if options.move_if_unavailable:
                dispatch(MOVE_FALLBACKS[placement])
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
    if resize:
        current_width, current_height = window["size"]
        step = max(1, round(height / 10))
        delta = step if placement == "taller" else -step
        available = max(1, monitor["y"] + top + height - window["at"][1])
        new_height = min(available, max(height // 4, current_height + delta))
        dispatch(f"resizewindowpixel exact {current_width} {new_height},{target}")
        return

    if snapped and window["floating"]:
        height = min(height, window["size"][1])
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
