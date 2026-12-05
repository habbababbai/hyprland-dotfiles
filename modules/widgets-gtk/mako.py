"""Read and control Mako while it remains the desktop notification daemon."""

from dataclasses import dataclass
import subprocess

from gi.repository import Gio, GLib

SERVICE = "org.freedesktop.Notifications"
PATH = "/fr/emersion/Mako"
INTERFACE = "fr.emersion.Mako"

@dataclass(frozen=True)
class Notice:
    id: int
    sender: str
    summary: str
    body: str
    icon: str = ""
    desktop_entry: str = ""
    active: bool = False
    urgency: int = 1
    actions: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Snapshot:
    notices: tuple[Notice, ...]
    dnd: bool = False
    owner: str = ""


def connect():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    owner, = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
                           "org.freedesktop.DBus", "GetNameOwner",
                           GLib.Variant("(s)", (SERVICE,)), None,
                           Gio.DBusCallFlags.NONE, 800, None).unpack()
    return bus, owner


def query(connection, method):
    bus, owner = connection
    return bus.call_sync(owner, PATH, INTERFACE, method, None, None,
                         Gio.DBusCallFlags.NONE, 800, None).unpack()[0]


def read_notices(items, active):
    for fields in items:
        yield Notice(
            id=fields["id"],
            sender=fields.get("app-name") or "Notification",
            summary=fields.get("summary", ""),
            body=fields.get("body", ""),
            icon=fields.get("app-icon", ""),
            desktop_entry=fields.get("desktop-entry", ""),
            urgency=fields.get("urgency", 1),
            active=active,
            actions=tuple(fields.get("actions", {}).items()) if active else (),
        )


def snapshot():
    connection = connect()
    active = tuple(read_notices(query(connection, "ListNotifications"), True))
    history = tuple(read_notices(query(connection, "ListHistory"), False))
    return Snapshot(active + history, "do-not-disturb" in query(connection, "ListModes"), connection[1])


def control(*args):
    subprocess.run(["makoctl", *args], check=True, timeout=1.5, capture_output=True)
