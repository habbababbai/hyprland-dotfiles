"""Spotify stream routing and album art for Quickshell."""

import json
from urllib.parse import unquote, urlparse
from urllib.request import urlopen

from desktop_audio import command, outputs

PREFIX = "org.mpris.MediaPlayer2."


def routes(service):
    name = service.removeprefix(PREFIX).split(".")[0].casefold()
    streams = json.loads(command("pactl", "--format=json", "list", "sink-inputs"))
    matches = [
        (stream["index"], int(stream["sink"]))
        for stream in streams
        if name in {stream.get("properties", {}).get(key, "").casefold()
                    for key in ("application.name", "application.process.binary")}
    ]
    if not matches:
        return (), (), None
    ids, assigned = zip(*matches)
    return tuple(ids), outputs(), assigned[0] if len(set(assigned)) == 1 else None


def move_streams(indices, name):
    for index in indices:
        command("pactl", "move-sink-input", str(index), name)


def cover(url):
    if not url:
        return None
    parsed = urlparse(url)
    limit = 2 * 1024 * 1024
    try:
        if parsed.scheme == "file" and parsed.netloc in ("", "localhost"):
            with open(unquote(parsed.path), "rb") as stream:
                data = stream.read(limit + 1)
        elif parsed.scheme == "https":
            with urlopen(url, timeout=1.4) as stream:
                data = stream.read(limit + 1)
        else:
            return None
    except (OSError, ValueError):
        return None
    return data if len(data) <= limit else None
