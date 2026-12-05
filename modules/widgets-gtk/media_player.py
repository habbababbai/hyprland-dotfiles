"""MPRIS player state and commands for the media panel."""

from dataclasses import dataclass
from functools import lru_cache
import json
import subprocess
from urllib.parse import unquote, urlparse
from urllib.request import urlopen

from gi.repository import Gio, GLib

from desktop_audio import command, outputs

PREFIX = "org.mpris.MediaPlayer2."
PATH = "/org/mpris/MediaPlayer2"
PLAYER = PREFIX + "Player"
PROPERTIES = "org.freedesktop.DBus.Properties"


def call(service, interface, method, parameters=None):
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    return bus.call_sync(service, PATH, interface, method, parameters, None,
                         Gio.DBusCallFlags.NO_AUTO_START, 1250, None)


def players():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    reply = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
                          "org.freedesktop.DBus", "ListNames", None, None,
                          Gio.DBusCallFlags.NONE, 1250, None)
    names = [name for name in reply.unpack()[0] if name.startswith(PREFIX)]
    return sorted(names, key=lambda service: not service.removeprefix(PREFIX).casefold().startswith("spotify"))


def action(service, method):
    call(service, PLAYER, method)


def setting(service, key, kind, value):
    call(service, PROPERTIES, "Set", GLib.Variant("(ssv)", (PLAYER, key, GLib.Variant(kind, value))))


def seek(service, track, seconds):
    call(service, PLAYER, "SetPosition", GLib.Variant("(ox)", (track, round(seconds * 1_000_000))))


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


@dataclass(frozen=True)
class Media:
    service: str
    title: str
    artist: str
    album: str
    art_url: str
    track: str
    duration: float
    position: float
    playing: bool
    can_control: bool
    can_seek: bool
    previous: bool
    following: bool
    shuffle: bool | None
    repeat: str | None
    volume: float | None
    streams: tuple = ()
    outputs: tuple = ()
    route: int | None = None


def snapshot():
    available = players()
    if not available:
        return None, None
    selected = None
    for service in available:
        try:
            values, = call(service, PROPERTIES, "GetAll", GLib.Variant("(s)", (PLAYER,))).unpack()
        except GLib.Error:
            continue
        if selected is None or values.get("PlaybackStatus") == "Playing":
            selected = service, values
        if service.removeprefix(PREFIX).casefold().startswith("spotify") or values.get("PlaybackStatus") == "Playing":
            break
    if not selected:
        return None, None
    service, values = selected
    meta = values.get("Metadata", {})
    try:
        streams, devices, route = routes(service)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        streams, devices, route = (), (), None
    art_url = meta.get("mpris:artUrl", "")
    return Media(
        service, meta.get("xesam:title", ""), ", ".join(meta.get("xesam:artist", ())),
        meta.get("xesam:album", ""), art_url, meta.get("mpris:trackid", ""),
        meta.get("mpris:length", 0) / 1_000_000, values.get("Position", 0) / 1_000_000,
        values.get("PlaybackStatus") == "Playing", values.get("CanControl", False),
        values.get("CanSeek", False), values.get("CanGoPrevious", False),
        values.get("CanGoNext", False), values.get("Shuffle"), values.get("LoopStatus"),
        values.get("Volume"), streams, devices, route,
    ), cover(art_url)


@lru_cache(maxsize=8)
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
