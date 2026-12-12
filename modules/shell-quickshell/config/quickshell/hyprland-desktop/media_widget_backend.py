"""Shared media artwork and routing for the local Quickshell widget."""

import base64
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "widgets-gtk"))
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf
import media_player


def artwork(url):
    data = media_player.cover(url)
    if not data:
        return {}
    loader = GdkPixbuf.PixbufLoader()
    loader.connect("size-prepared", lambda source, w, h: source.set_size(
        max(1, min(w, 256)), max(1, min(h, 256))))
    loader.write(data)
    loader.close()
    pixbuf = loader.get_pixbuf()
    if pixbuf is None:
        return {}
    _, png = pixbuf.save_to_bufferv("png", [], [])
    tiny = pixbuf.scale_simple(1, 1, GdkPixbuf.InterpType.BILINEAR)
    rgb = tiny.get_pixels()[:3]
    return {"art": "data:image/png;base64," + base64.b64encode(png).decode("ascii"),
            "tint": "#" + "".join(f"{channel // 3:02x}" for channel in rgb)}


def main():
    operation, *args = sys.argv[1:]
    if operation == "art":
        return artwork(args[0])
    if operation in ("routes", "route"):
        streams, devices, route = media_player.routes(args[0])
        if operation == "route" and any(item.name == args[1] for item in devices):
            media_player.move_streams(streams, args[1])
            streams, devices, route = media_player.routes(args[0])
        return {"route": route, "outputs": [
            {"index": item.index, "name": item.name, "description": item.description}
            for item in devices
        ]}

    path = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "desktop-widgets/media-preset"
    presets = ("Mini", "Compact", "Large")
    if operation == "preset" and args and args[0] in presets:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(args[0] + "\n")
    try:
        value = path.read_text().strip()
    except OSError:
        value = "Compact"
    return {"preset": value if value in presets else "Compact"}


if __name__ == "__main__":
    try:
        print(json.dumps(main()))
    except (OSError, ValueError, RuntimeError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
