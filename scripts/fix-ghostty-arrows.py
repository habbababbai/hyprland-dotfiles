#!/usr/bin/env python3
"""Restore text-editing arrow keys in Ghostty on Hyprland."""

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--apply", action="store_true", help="update Ghostty and restart Toshy")
args = parser.parse_args()
config_home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
ghostty = config_home / "ghostty/config"
toshy = config_home / "toshy/toshy_config.py"

ghostty_old = ghostty.read_text()
toshy_old = toshy.read_text()
ghostty_block = """\
# Send editing keys to the program running inside the terminal.
keybind = ctrl+shift+arrow_left=unbind
keybind = ctrl+shift+arrow_right=unbind
keybind = shift+arrow_left=unbind
keybind = shift+arrow_right=unbind
keybind = shift+arrow_up=unbind
keybind = shift+arrow_down=unbind
"""
ghostty_new = ghostty_old
if ghostty_block not in ghostty_old:
    ghostty_new = f"{ghostty_old.rstrip()}\n\n{ghostty_block}"

anchor = 'keymap("Ghostty terminal overrides", {\n'
toshy_block = """\
# Handle editing chords before the general terminal tab-navigation map.
if DESKTOP_ENV == "hyprland":
    keymap("Ghostty editing arrows on Hyprland", {
        C("RC-Left"): C("Home"),
        C("RC-Right"): C("End"),
        C("Shift-RC-Left"): C("Shift-Home"),
        C("Shift-RC-Right"): C("Shift-End"),
    }, when=lambda ctx: cnfg.screen_has_focus and ctx_kbd_is_apple
       and not ctx_app_is_remote and hmp_is_term_ghostty(ctx))

"""
if toshy_old.count(anchor) != 1:
    raise SystemExit("Expected one existing Ghostty override in Toshy.")
toshy_new = toshy_old
if toshy_block not in toshy_old:
    toshy_new = toshy_old.replace(anchor, toshy_block + anchor)
compile(toshy_new, str(toshy), "exec")

with tempfile.TemporaryDirectory() as temporary:
    candidate = Path(temporary) / "config"
    candidate.write_text(ghostty_new)
    for include in ("platform.conf", "themes", "shaders"):
        source = ghostty.parent / include
        if source.exists():
            (candidate.parent / include).symlink_to(source)
    subprocess.run(["ghostty", "+validate-config", f"--config-file={candidate}"], check=True)

if args.apply:
    subprocess.run(["systemctl", "--user", "is-active", "--quiet", "toshy-config.service"], check=True)
    backup = Path(tempfile.mkdtemp(prefix="ghostty-arrows-backup-", dir=config_home))
    for path in (ghostty, toshy):
        shutil.copy2(path, backup / path.name)
    try:
        ghostty.write_text(ghostty_new)
        toshy.write_text(toshy_new)
        subprocess.run(["systemctl", "--user", "restart", "toshy-config.service"], check=True)
    except Exception:
        for path in (ghostty, toshy):
            shutil.copy2(backup / path.name, path)
        subprocess.run(["systemctl", "--user", "restart", "toshy-config.service"], check=False)
        raise
    print(f"Previous configs saved to {backup}")
    print("Reload Ghostty with physical Control+Shift+Comma, or restart Ghostty.")
else:
    print("Ghostty configuration and Toshy Python syntax passed validation.")
