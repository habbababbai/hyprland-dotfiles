"""Switch the internal and external Hyprland outputs with a timed rollback."""

import fcntl
import json
import os
from pathlib import Path
import select
import sys
import subprocess
import time

LABELS = {
    "extend": "Extend",
    "internal": "Internal only",
    "external": "External only",
    "duplicate": "Duplicate",
}


def ctl(*args):
    return subprocess.check_output(["hyprctl", *args], text=True, timeout=3).strip()


def monitors():
    return {m["name"]: m for m in json.loads(ctl("-j", "monitors", "all"))}


def enabled(outputs, name):
    return name in outputs and not outputs[name]["disabled"]


def display_pair(outputs):
    internal = [name for name in outputs if name.startswith(("eDP-", "LVDS-", "DSI-"))]
    external = [name for name in outputs if name not in internal]
    if len(internal) != 1 or len(external) > 1:
        raise RuntimeError("Display mode needs one built-in display and at most one external display.")
    return internal[0], next(iter(external), None)


def mirrored(outputs, external):
    return enabled(outputs, external) and outputs[external]["mirrorOf"] != "none"


def current_mode(outputs, internal, external):
    if not enabled(outputs, external):
        return "internal"
    if not enabled(outputs, internal):
        return "external"
    return "duplicate" if mirrored(outputs, external) else "extend"


def rule(output, settings):
    result = ctl("keyword", "monitor", f"{output},{settings}")
    if result != "ok":
        raise RuntimeError(result)


def wait_until(check):
    for _ in range(25):
        if check():
            return
        time.sleep(0.1)
    raise RuntimeError("Hyprland did not finish applying the display mode.")


def apply(mode, internal, external):
    outputs = monitors()
    if mode != "internal" and external not in outputs:
        raise RuntimeError("Connect an external display first.")

    # Keep a non-mirrored output available when changing the external output.
    if mode != "external" or mirrored(outputs, external):
        rule(internal, "preferred,auto,auto")
        wait_until(lambda: enabled(monitors(), internal))

    if mirrored(outputs, external) and mode != "duplicate":
        rule(external, "disable")
        wait_until(lambda: not enabled(monitors(), external))

    if mode == "external":
        rule(external, "preferred,auto,auto")
        wait_until(lambda: enabled(monitors(), external))
        rule(internal, "disable")
    elif external in outputs:
        settings = {
            "internal": "disable",
            "extend": "preferred,auto-right,auto",
            "duplicate": f"preferred,auto,auto,mirror,{internal}",
        }
        rule(external, settings[mode])
    wait_until(lambda: current_mode(monitors(), internal, external) == mode)


def restore_layout(previous):
    # Enable the previously usable source displays, then restore mirrors and disabled outputs.
    for name, output in previous.items():
        if not output["disabled"] and output["mirrorOf"] == "none":
            restore_output(name, output)
    for name, output in previous.items():
        if not output["disabled"] and output["mirrorOf"] != "none":
            restore_output(name, output)
    for name, output in previous.items():
        if output["disabled"] and name in monitors():
            rule(name, "disable")


def restore_output(name, output):
    if name not in monitors():
        return
    mode = f'{output["width"]}x{output["height"]}@{output["refreshRate"]}'
    settings = f'{mode},{output["x"]}x{output["y"]},{output["scale"]},transform,{output["transform"]}'
    if output["mirrorOf"] != "none":
        settings += f',mirror,{output["mirrorOf"]}'
    rule(name, settings)


def request(entries, current, timeout):
    deadline = None if timeout is None else time.monotonic() + timeout
    try:
        print(json.dumps({"choices": list(entries), "current": current, "deadline": deadline, "timeout": timeout}),
              flush=True)
    except BrokenPipeError:
        return None

    # EOF, timeout, or an unknown selection all take the existing rollback path.
    wait = None if deadline is None else max(0, deadline - time.monotonic())
    ready, _, _ = select.select([sys.stdin], [], [], wait)
    if not ready:
        return None
    answer = sys.stdin.readline().rstrip("\n")
    return answer if answer in entries else None


def notify(message):
    subprocess.run(["notify-send", "Display mode", message], check=False)


def menu():
    outputs = monitors()
    internal, external = display_pair(outputs)
    previous = current_mode(outputs, internal, external)
    modes = LABELS if external else {"internal": LABELS["internal"]}
    selection = request(list(modes.values()), LABELS[previous], None)
    mode = next((name for name, label in modes.items() if label == selection), None)
    if mode is None or mode == previous:
        return None

    try:
        apply(mode, internal, external)
        keep = "Keep this display mode"
        if request([keep, "Revert"], selection, 15) == keep:
            return (internal, external) if mode == "external" else None
    except (RuntimeError, subprocess.SubprocessError) as error:
        notify(str(error))

    if external and external not in monitors():
        apply("internal", internal, external)
    else:
        restore_layout(outputs)
    return None


def main():
    directory = Path(os.environ["XDG_RUNTIME_DIR"])
    signature = os.environ["HYPRLAND_INSTANCE_SIGNATURE"]
    with (directory / f"display-modes-{signature}.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return
        try:
            pair = menu()
            if pair:
                internal, external = pair
                while enabled(monitors(), external) and not enabled(monitors(), internal):
                    time.sleep(1)
                if not enabled(monitors(), internal):
                    apply("internal", internal, external)
        except (RuntimeError, subprocess.SubprocessError) as error:
            notify(str(error))


if __name__ == "__main__":
    main()
