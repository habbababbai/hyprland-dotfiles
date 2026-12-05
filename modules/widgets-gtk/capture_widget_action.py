"""Run a selection through the existing desktop Capture backend."""

import argparse
from pathlib import Path

from backend import script_path
import runpy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action")
    parser.add_argument("--display")
    parser.add_argument("--backend", type=Path,
                        default=script_path("capture.py"))
    options = parser.parse_args()
    menu = runpy.run_path(str(options.backend))["capture_menu"]

    def choose(prompt, entries):
        selected = options.display if prompt.startswith("Display") else options.action
        return entries.index(selected) if selected in entries else None

    menu.__globals__["choose"] = choose
    menu()


if __name__ == "__main__":
    main()
