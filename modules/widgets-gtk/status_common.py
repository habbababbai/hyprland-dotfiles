"""Shared controls and asynchronous polling for Waybar status panels."""

from concurrent.futures import ThreadPoolExecutor
import subprocess

from popup import GLib, Gtk, LayerPopup
from gi.repository import Pango


def label(text="", style=None, expand=False):
    item = Gtk.Label(label=text, xalign=0, hexpand=expand)
    item.set_ellipsize(Pango.EllipsizeMode.END)
    if style:
        item.add_css_class(style)
    return item


def button(text, callback, *, icon=False):
    item = Gtk.Button(icon_name=text) if icon else Gtk.Button(label=text)
    item.connect("clicked", lambda _: callback())
    return item


def slider(limit, callback):
    item = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, limit, 1)
    item.set_draw_value(False)
    item.set_hexpand(True)
    item.connect("value-changed", callback)
    return item


class StatusPanel(LayerPopup):
    def __init__(self, app, options, title, width):
        super().__init__(app, options, title=title, namespace="notifications", preferred_width=width)
        self.options = options
        frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        frame.add_css_class("widget-panel")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        content.set_margin_top(13)
        content.set_margin_bottom(12)
        content.set_margin_start(13)
        content.set_margin_end(13)
        frame.append(content)
        self.set_child(frame)
        self.heading = Gtk.Box(spacing=8)
        self.heading.append(label(title, "heading", True))
        content.append(self.heading)
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        content.append(self.body)
        self.status = label("", "widget-muted")
        self.status.set_visible(False)
        content.append(self.status)

    def message(self, text):
        self.status.set_text(text)
        self.status.set_visible(bool(text))


class PollingPanel(StatusPanel):
    def __init__(self, app, options, title, width):
        super().__init__(app, options, title, width)
        self.executor = None if options.fixture else ThreadPoolExecutor(max_workers=1)
        self.job = None
        self.refresh_timer = 0
        self.debounced = {}

    def start_polling(self):
        if self.executor:
            self.refresh()
        else:
            self.reveal()

    def refresh(self):
        if self.job is None:
            self.submit()
        return GLib.SOURCE_CONTINUE

    def submit(self, action=None):
        if not self.executor or self.closing:
            return

        def run():
            if action:
                action()
            return self.snapshot()

        # The single worker preserves order when users change several controls.
        self.job = self.executor.submit(run)
        self.job.add_done_callback(lambda future: GLib.idle_add(self.finish, future))

    def finish(self, future):
        if self.closing:
            return GLib.SOURCE_REMOVE
        if self.job is future:
            self.job = None
        try:
            self.message("")
            self.update(future.result())
        except (OSError, ValueError, KeyError, GLib.Error, subprocess.SubprocessError) as error:
            self.message("Could not read or update this control.")
            print(error, flush=True)
        if not self.get_visible():
            self.reveal()
            self.refresh_timer = GLib.timeout_add(1250, self.refresh)
        return GLib.SOURCE_REMOVE

    def debounce(self, key, callback):
        if previous := self.debounced.get(key):
            GLib.source_remove(previous[0])

        def run():
            self.debounced.pop(key, None)
            self.submit(callback)
            return GLib.SOURCE_REMOVE

        self.debounced[key] = GLib.timeout_add(125, run), callback

    def on_close(self, *_):
        super().on_close(*_)
        if self.refresh_timer:
            GLib.source_remove(self.refresh_timer)
        for timer, callback in self.debounced.values():
            GLib.source_remove(timer)
            if self.executor:
                self.executor.submit(callback)
        if self.executor:
            self.executor.shutdown(wait=False)
        return False
