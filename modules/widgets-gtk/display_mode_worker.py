"""Run the existing display-mode transaction with a GTK prompt over stdio."""

import argparse
import importlib.util
import json
from pathlib import Path

from backend import script_path
import select
import sys
import time


def request(entries, current, timeout):
    deadline = None if timeout is None else time.monotonic() + timeout
    try:
        print(json.dumps({"choices": list(entries), "current": current, "deadline": deadline}),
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


def fixture():
    modes = ("Extend", "Internal only", "External only", "Duplicate")
    mode = request(modes, "Extend", None)
    if mode and mode != "Extend":
        request(("Keep this display mode", "Revert"), mode, 15)


def live(backend_path):
    spec = importlib.util.spec_from_file_location("local_display_modes", backend_path)
    backend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backend)

    def choose(_prompt, entries, timeout=None):
        outputs = backend.monitors()
        pair = backend.display_pair(outputs)
        current = backend.LABELS[backend.current_mode(outputs, *pair)]
        return request(entries, current, timeout)

    # Keep the existing lock, display rules, validation, rollback, and HDMI watcher.
    backend.choose = choose
    backend.main()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", action="store_true")
    parser.add_argument("--backend", type=Path,
                        default=script_path("display-modes.py"))
    options = parser.parse_args()
    if options.fixture:
        fixture()
    else:
        live(options.backend)


if __name__ == "__main__":
    main()
