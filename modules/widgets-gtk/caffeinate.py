"""A Caffeinate control for this Hyprland session's idle lock."""

import argparse
import math
import os
from pathlib import Path
import subprocess
import sys
import time

from popup import Gdk, GLib, Gtk, Layer, LayerPopup, load_style
from gi.repository import Gio

OPTIONS = (
    ("Off", 0),
    ("15 minutes", 900),
    ("30 minutes", 1800),
    ("1 hour", 3600),
    ("Until turned off", None),
)


def acquire_idle_hold():
    bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
    reply, descriptors = bus.call_with_unix_fd_list_sync(
        "org.freedesktop.login1", "/org/freedesktop/login1",
        "org.freedesktop.login1.Manager", "Inhibit",
        GLib.Variant("(ssss)", ("idle", "Caffeinate", "Prevent automatic idle locking", "block")),
        GLib.VariantType.new("(h)"), Gio.DBusCallFlags.NONE, 1500, None, None,
    )
    return descriptors.get(reply.unpack()[0])


class IdleHold:
    def __init__(self, app, *, fixture=False):
        self.app = app
        self.fixture = fixture
        self.fd = None
        self.timer = 0
        self.duration = 0
        self.deadline = None

    def change(self, duration):
        if duration == 0:
            self.stop()
            return

        if self.duration == 0 and not self.fixture:
            self.fd = acquire_idle_hold()
            self.app.hold()
        self.duration = duration
        self.deadline = None if duration is None else time.monotonic() + duration
        if not self.timer:
            self.timer = GLib.timeout_add_seconds(1, self.tick)
        self.app.update_state()

    def stop(self):
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        self.duration = 0
        self.deadline = None
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None
            self.app.release()
        self.app.update_state()

    def tick(self):
        if self.deadline is not None and time.monotonic() >= self.deadline:
            self.timer = 0
            self.stop()
            return GLib.SOURCE_REMOVE
        self.app.update_state()
        return GLib.SOURCE_CONTINUE

    def description(self):
        if self.duration == 0:
            return "Idle locking follows your settings"
        if self.deadline is None:
            return "Staying awake until turned off"
        remaining = max(0, math.ceil(self.deadline - time.monotonic()))
        minutes, seconds = divmod(remaining, 60)
        return f"Staying awake · {minutes}:{seconds:02d} left"


class Menu(LayerPopup):
    def __init__(self, app, options):
        super().__init__(app, options, title="Caffeinate", namespace="desktop-widgets", preferred_width=318)
        self.app = app
        frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        frame.add_css_class("widget-panel")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        content.set_margin_top(13)
        content.set_margin_bottom(11)
        content.set_margin_start(12)
        content.set_margin_end(12)
        frame.append(content)
        self.set_child(frame)

        title = Gtk.Label(label="Caffeinate", xalign=0)
        title.add_css_class("heading")
        content.append(title)
        self.status = Gtk.Label(xalign=0)
        self.status.add_css_class("switcher-app")
        content.append(self.status)

        rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, activate_on_single_click=True)
        rows.add_css_class("switcher-list")
        rows.add_css_class("caffeinate-options")
        rows.connect("row-activated", lambda _, row: app.change(row.duration))
        content.append(rows)
        self.indicators = {}
        for caption, duration in OPTIONS:
            row = Gtk.ListBoxRow()
            line = Gtk.Box(spacing=8)
            text = Gtk.Label(label=caption, xalign=0, hexpand=True)
            line.append(text)
            current = Gtk.Image.new_from_icon_name("object-select-symbolic")
            current.set_pixel_size(15)
            current.add_css_class("caffeinate-current")
            line.append(current)
            row.duration = duration
            row.set_child(line)
            rows.append(row)
            self.indicators[duration] = current
        self.error = Gtk.Label(xalign=0, wrap=True)
        self.error.add_css_class("caffeinate-error")
        self.error.set_visible(False)
        content.append(self.error)
        self.update_state()

    def update_state(self):
        state = self.app.idle_hold
        for duration, indicator in self.indicators.items():
            indicator.set_visible(duration == state.duration)
        self.status.set_text(state.description())
        if state.duration == 0:
            self.status.remove_css_class("caffeinate-active")
        else:
            self.status.add_css_class("caffeinate-active")

    def show_error(self, message):
        self.error.set_text(message)
        self.error.set_visible(bool(message))


class Preview(Gtk.Application):
    def __init__(self, options):
        if options.fixture:
            super().__init__(application_id="local.desktop.CaffeinatePreview",
                             flags=Gio.ApplicationFlags.NON_UNIQUE)
        else:
            super().__init__(application_id="local.desktop.Caffeinate")
        self.options = options
        self.idle_hold = IdleHold(self, fixture=options.fixture)
        self.startup_error = False
        self.style_loaded = False

    def do_startup(self):
        Gtk.Application.do_startup(self)
        self.status_action = Gio.SimpleAction.new_stateful(
            "status", None, GLib.Variant("(bs)", (False, self.idle_hold.description())),
        )
        self.status_action.connect("change-state", lambda *_: None)
        self.add_action(self.status_action)

    def do_activate(self):
        if opened := self.get_windows():
            opened[0].close()
            return
        try:
            if not Layer.is_supported():
                raise RuntimeError("The compositor does not support GTK 4 Layer Shell")
            if not self.style_loaded:
                load_style(Gdk.Display.get_default(), self.options.palette, "caffeinate.css")
                self.style_loaded = True
            menu = Menu(self, self.options)
            menu.reveal()
            if self.options.seconds:
                GLib.timeout_add_seconds(self.options.seconds, self.close_preview, menu)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            self.startup_error = True
            print(f"Caffeinate: {error}", file=sys.stderr)
            self.quit()

    @staticmethod
    def close_preview(menu):
        if menu.get_visible():
            menu.close()
        return GLib.SOURCE_REMOVE

    def update_state(self):
        idle = self.idle_hold
        self.status_action.set_state(GLib.Variant("(bs)", (idle.duration != 0, idle.description())))
        if opened := self.get_windows():
            opened[0].update_state()

    def change(self, duration):
        menu = self.get_windows()[0]
        try:
            self.idle_hold.change(duration)
        except (OSError, GLib.Error) as error:
            print(f"Caffeinate: {error}", file=sys.stderr)
            menu.show_error("Could not prevent idle locking.")
        else:
            menu.show_error("")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture", action="store_true", help="simulate Caffeinate modes")
    parser.add_argument("--output", help="Hyprland output for the preview")
    parser.add_argument("--anchor-x", type=int, help="horizontal anchor in output-local pixels")
    parser.add_argument("--seconds", type=int, default=0, help="automatically close the preview")
    cfg = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    parser.add_argument("--palette", type=Path, default=cfg / "waybar" / "github-dark.css")
    options = parser.parse_args()
    options.toggle = True
    app = Preview(options)
    result = app.run([])
    return 1 if app.startup_error else result


if __name__ == "__main__":
    raise SystemExit(main())
