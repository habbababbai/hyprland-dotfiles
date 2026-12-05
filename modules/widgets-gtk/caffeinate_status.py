"""Publish the Caffeinate state to Waybar."""

import json

from gi.repository import Gio, GLib

active, description = False, "Idle locking follows your settings"
try:
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    (enabled, _, states), = bus.call_sync(
        "local.desktop.Caffeinate", "/local/desktop/Caffeinate",
        "org.gtk.Actions", "Describe", GLib.Variant("(s)", ("status",)),
        GLib.VariantType.new("((bgav))"), Gio.DBusCallFlags.NO_AUTO_START, 600, None,
    ).unpack()
    if enabled and states:
        active, description = states[0]
except GLib.Error:
    pass

print(json.dumps({
    # Give the active glyph an explicit Pango foreground in Waybar's label.
    "text": '<span foreground="#56d364"></span>' if active else "",
    "class": "activated" if active else "deactivated",
    "tooltip": f"Caffeinate · {description}",
}))
