#!/usr/bin/env python3
"""Render the Toshy OmniWM keymap with the scrolling resize shortcuts."""

import sys
from pathlib import Path


path = Path(sys.argv[1])
text = path.read_text()
anchor = '    keymap("OmniWM physical Apple keyboard shortcuts", {\n'
bindings = """\
        C("LA-Shift-Minus"): C("Super-Alt-F23"),
        C("LA-Shift-Equal"): C("Super-Alt-F24"),
        C("LC-LA-Minus"): C("Super-Alt-F23"),
        C("LSuper-LA-Minus"): C("Super-Alt-F23"),
        C("LC-LA-Equal"): C("Super-Alt-F24"),
        C("LSuper-LA-Equal"): C("Super-Alt-F24"),
        C("LC-LA-Shift-Equal"): C("Super-Alt-Shift-F24"),
        C("LSuper-LA-Shift-Equal"): C("Super-Alt-Shift-F24"),
"""
if text.count(anchor) != 1 or 'if DESKTOP_ENV == "hyprland":\n' + anchor not in text:
    sys.exit("Expected the existing Hyprland-only OmniWM keymap in Toshy.")
missing = []
for binding in bindings.splitlines(keepends=True):
    if binding in text:
        continue
    if binding.split(": ")[0] + ":" in text:
        sys.exit("A Toshy resize chord already exists. Review its mapping before applying.")
    missing.append(binding)
text = text.replace(anchor, anchor + "".join(missing))
compile(text, str(path), "exec")
sys.stdout.write(text)
