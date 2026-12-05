"""Shared Hyprland placement, transparency, and keyboard focus for GTK widgets."""

import json
from pathlib import Path
import subprocess

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gdk, GLib, Gtk, Gtk4LayerShell as Layer


HERE = Path(__file__).resolve().parent
GAP = 8


def choose_position(display, options):
    monitors = list(display.get_monitors())
    if not monitors:
        raise ValueError("No Wayland outputs found")
    if options.output:
        for monitor in monitors:
            if monitor.get_connector() == options.output:
                return monitor, options.anchor_x
        raise ValueError(f"No output named {options.output}")

    cursor = subprocess.run(["hyprctl", "-j", "cursorpos"], text=True,
                            capture_output=True, timeout=1, check=True)
    point = json.loads(cursor.stdout)
    for monitor in monitors:
        area = monitor.get_geometry()
        if area.x <= point["x"] < area.x + area.width and area.y <= point["y"] < area.y + area.height:
            anchor = options.anchor_x
            if anchor is None and options.toggle and point["y"] - area.y < 48:
                anchor = point["x"] - area.x
            return monitor, anchor
    return monitors[0], options.anchor_x


def load_style(display, palette, widget_css):
    provider = Gtk.CssProvider()
    provider.connect("parsing-error", lambda _, section, error:
                     print(f"CSS {section.to_string()}: {error.message}", flush=True))
    content = [palette.read_text(), (HERE / "widget.css").read_text(),
               (HERE / widget_css).read_text()]
    provider.load_from_string("\n".join(content))
    Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)


class LayerPopup(Gtk.ApplicationWindow):
    def __init__(self, app, options, *, title, namespace, preferred_width, left_aligned=False):
        super().__init__(application=app, title=title)
        self.has_focus = False
        self.closing = False
        self.monitors = self.get_display().get_monitors()
        self.backdrops = {}
        self.monitor_watch = 0
        monitor, requested_x = choose_position(self.get_display(), options)
        area = monitor.get_geometry()
        self.output_height = area.height
        width = min(preferred_width, area.width - 24)
        self.panel_width = width
        if getattr(options, "center_under_bar", False):
            desired_left = (area.width - width) // 2
        elif left_aligned:
            desired_left = 12 if requested_x is None else requested_x - 12
        else:
            anchor_x = requested_x if requested_x is not None else area.width - 180
            desired_left = anchor_x - width // 2
        left = max(12, min(desired_left, area.width - width - 12))

        Layer.init_for_window(self)
        Layer.set_namespace(self, namespace)
        Layer.set_monitor(self, monitor)
        Layer.set_layer(self, Layer.Layer.OVERLAY)
        Layer.set_anchor(self, Layer.Edge.TOP, True)
        Layer.set_anchor(self, Layer.Edge.LEFT, True)
        Layer.set_margin(self, Layer.Edge.TOP, GAP)
        Layer.set_margin(self, Layer.Edge.LEFT, left)
        Layer.set_exclusive_zone(self, 0)
        Layer.set_keyboard_mode(self, Layer.KeyboardMode.NONE)
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_default_size(width, -1)
        self.add_css_class("widget-surface")

        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.on_key)
        self.add_controller(keys)
        pointer = Gtk.EventControllerLegacy()
        pointer.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        pointer.connect("event", self.on_pointer)
        self.add_controller(pointer)
        self.connect("notify::is-active", self.on_focus_changed)
        self.connect("close-request", self.on_close)

    def on_key(self, _controller, key, _keycode, _state):
        if key == Gdk.KEY_Escape:
            self.close()
            return True
        return False

    def on_pointer(self, _controller, event):
        if event is None:
            return False
        kind = event.get_event_type()
        if kind == Gdk.EventType.TOUCH_END or (
            kind == Gdk.EventType.BUTTON_RELEASE and event.get_button() == Gdk.BUTTON_PRIMARY
        ):
            if Layer.get_keyboard_mode(self) == Layer.KeyboardMode.NONE:
                GLib.idle_add(self.focus_after_click)
        return False

    def focus_after_click(self):
        if self.get_visible() and not self.closing:
            # Hyprland focuses an existing layer when it switches to exclusive.
            # Release that mode as soon as the keyboard enter is delivered.
            Layer.set_keyboard_mode(self, Layer.KeyboardMode.EXCLUSIVE)
        return GLib.SOURCE_REMOVE

    def on_focus_changed(self, *_):
        if self.is_active():
            self.has_focus = True
            if Layer.get_keyboard_mode(self) == Layer.KeyboardMode.EXCLUSIVE:
                Layer.set_keyboard_mode(self, Layer.KeyboardMode.ON_DEMAND)
        elif self.has_focus and not self.closing:
            self.close()

    def sync_backdrops(self, *_):
        outputs = list(self.monitors)
        for monitor in tuple(self.backdrops):
            if monitor not in outputs:
                self.backdrops.pop(monitor).destroy()

        for monitor in outputs:
            if monitor in self.backdrops:
                continue
            backdrop = Gtk.Window()
            backdrop.set_decorated(False)
            backdrop.add_css_class("widget-dismiss")
            Layer.init_for_window(backdrop)
            Layer.set_namespace(backdrop, "desktop-widget-dismiss")
            Layer.set_monitor(backdrop, monitor)
            # Backdrops sit above Waybar and below the popup without taking focus.
            Layer.set_layer(backdrop, Layer.Layer.TOP)
            Layer.set_exclusive_zone(backdrop, -1)
            Layer.set_keyboard_mode(backdrop, Layer.KeyboardMode.NONE)
            for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
                Layer.set_anchor(backdrop, edge, True)
            click = Gtk.GestureClick(button=0)
            click.connect("pressed", lambda *_: self.close())
            backdrop.add_controller(click)
            self.backdrops[monitor] = backdrop
            backdrop.set_visible(True)

    def on_close(self, *_):
        self.closing = True
        if self.monitor_watch:
            self.monitors.disconnect(self.monitor_watch)
            self.monitor_watch = 0
        for backdrop in self.backdrops.values():
            backdrop.destroy()
        self.backdrops.clear()
        return False

    def fit_content_height(self):
        _, height, _, _ = self.get_child().measure(Gtk.Orientation.VERTICAL, self.panel_width)
        self.set_default_size(self.panel_width, height)

    def reveal(self):
        if not self.get_visible() and not self.closing:
            self.fit_content_height()
            # Map the popup before creating dismiss surfaces on every monitor.
            self.set_visible(True)
            GLib.idle_add(self.start_backdrops)

    def start_backdrops(self):
        if not self.closing:
            self.monitor_watch = self.monitors.connect("items-changed", self.sync_backdrops)
            self.sync_backdrops()
        return GLib.SOURCE_REMOVE
