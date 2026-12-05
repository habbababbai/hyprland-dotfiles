"""Show pending Mako notifications in Waybar."""

import json
import os
from pathlib import Path
import tempfile

from gi.repository import GLib

import mako


def marker():
    return Path(os.environ["XDG_RUNTIME_DIR"]) / "gtk-widget-notification-dismissed.json"


def dismissed(owner):
    try:
        data = json.loads(marker().read_text())
        if data.get("owner") == owner:
            return set(data["ids"])
    except (OSError, ValueError, KeyError):
        pass
    return set()


def pending(snapshot):
    hidden = dismissed(snapshot.owner)
    return tuple(notice for notice in snapshot.notices if notice.id not in hidden)


def record_dismissal(snapshot, ids):
    if not snapshot.owner or not ids:
        return
    retained = {notice.id for notice in snapshot.notices}
    hidden = (dismissed(snapshot.owner) & retained) | set(ids)
    path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", dir=marker().parent, delete=False) as out:
            path = Path(out.name)
            json.dump({"owner": snapshot.owner, "ids": sorted(hidden)}, out)
        path.replace(marker())
    finally:
        if path is not None:
            path.unlink(missing_ok=True)


def item(snapshot):
    count = len({notice.id for notice in pending(snapshot)})
    icon = "" if snapshot.dnd else ""
    qualifier = " · Do Not Disturb" if snapshot.dnd else ""
    text = f'<span size="large">{icon}</span>' + (f" {count}" if count else "")
    return {
        "text": text,
        "class": ["unread" if count else "empty"] + (["dnd"] if snapshot.dnd else []),
        "tooltip": f"{count} pending notification{'s' if count != 1 else ''}{qualifier}",
    }


if __name__ == "__main__":
    try:
        snapshot = mako.snapshot()
    except (GLib.Error, OSError, ValueError, KeyError):
        snapshot = mako.Snapshot(())
    print(json.dumps(item(snapshot)))
