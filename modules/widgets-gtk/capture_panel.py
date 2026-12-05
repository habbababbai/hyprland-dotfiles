"""Centered GTK picker for the existing screenshot and recording actions."""

from pathlib import Path
import json
import subprocess
import sys

from popup import Gdk, Gtk, Layer
from backend import script_path
from status_common import StatusPanel, button, label
from windows import read as hyprland_query


SCOPES = (
    ("Display", "video-display-symbolic", "An entire monitor"),
    ("Window", "focus-windows-symbolic", "One application window"),
    ("Selection", "edit-select-all-symbolic", "An area you draw"),
)

ROOT = Path(__file__).resolve().parent
SCRIPT = script_path("capture.py")


class CapturePanel(StatusPanel):
    def __init__(self, app, options):
        super().__init__(app, options, "Capture", 570)
        for edge in (Layer.Edge.TOP, Layer.Edge.LEFT):
            Layer.set_anchor(self, edge, False)
            Layer.set_margin(self, edge, 0)
        Layer.set_exclusive_zone(self, -1)
        Layer.set_keyboard_mode(self, Layer.KeyboardMode.ON_DEMAND)
        self.get_child().add_css_class("capture-panel")
        self.mode = "Screenshot"
        self.heading_label = self.heading.get_first_child()
        self.select_display = False
        self.show_choices()

    def clear(self):
        while item := self.body.get_first_child():
            self.body.remove(item)

    def show_choices(self):
        self.clear()
        self.select_display = False
        self.heading_label.set_text("Capture")
        self.message("")
        active = False
        if not self.options.fixture:
            try:
                raw = subprocess.check_output((sys.executable, "-B", str(SCRIPT), "status"), timeout=1.5)
                active = json.loads(raw)["class"] == "recording"
            except (OSError, ValueError, KeyError, subprocess.SubprocessError):
                self.message("Could not check the recorder.")
        if active:
            recording = Gtk.Box(spacing=10)
            recording.add_css_class("capture-recording")
            recording.append(Gtk.Image(icon_name="media-record-symbolic"))
            recording.append(label("Recording in progress", expand=True))
            recording.append(button("Stop recording", lambda: self.run("Stop recording")))
            self.body.append(recording)
            return
        modes = Gtk.Box(spacing=4, homogeneous=True)
        modes.add_css_class("capture-modes")
        cards = Gtk.Box(spacing=10, homogeneous=True)
        scope_buttons = []
        for scope, icon, description in SCOPES:
            card = button("", lambda chosen=scope: self.select(f"{self.mode} · {chosen}"))
            card.add_css_class("capture-card")
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            content.append(Gtk.Image(icon_name=icon, pixel_size=27))
            content.append(Gtk.Label(label=scope, css_classes=["capture-card-title"]))
            content.append(Gtk.Label(label=description, wrap=True,
                                     justify=Gtk.Justification.CENTER, css_classes=["widget-muted"]))
            card.set_child(content)
            cards.append(card)
            scope_buttons.append((scope, card))
        for mode, icon in (("Screenshot", "camera-photo-symbolic"), ("Record", "media-record-symbolic")):
            tab = Gtk.ToggleButton()
            tab.add_css_class("capture-mode")
            if previous := modes.get_first_child():
                tab.set_group(previous)
            content = Gtk.Box(spacing=7, halign=Gtk.Align.CENTER)
            content.append(Gtk.Image(icon_name=icon))
            content.append(Gtk.Label(label=mode))
            tab.set_child(content)
            tab.set_active(mode == self.mode)
            tab.connect("toggled", self.change_mode, mode, scope_buttons)
            modes.append(tab)
        self.body.append(modes)
        self.body.append(cards)
        for scope, card in scope_buttons:
            card.set_tooltip_text(f"{self.mode} · {scope}")

    def change_mode(self, tab, mode, scope_buttons):
        if tab.get_active():
            self.mode = mode
            for scope, card in scope_buttons:
                card.set_tooltip_text(f"{mode} · {scope}")

    def select(self, action):
        if not action.endswith("Display"):
            self.run(action)
            return
        try:
            outputs = ([{"name": "HDMI-A-1"}, {"name": "eDP-1"}] if self.options.fixture else
                       hyprland_query("monitors"))
        except (OSError, ValueError, subprocess.SubprocessError):
            self.message("Could not read the displays.")
            return
        if len(outputs) == 1:
            self.run(action, outputs[0]["name"])
        elif outputs:
            self.select_display = True
            self.clear()
            self.heading_label.set_text("Choose a display")
            self.body.append(label(action, "widget-muted"))
            for output in outputs:
                name = output["name"]
                details = output.get("description", name)
                row = button("", lambda chosen=name: self.run(action, chosen))
                row.add_css_class("capture-display")
                content = Gtk.Box(spacing=10)
                content.append(Gtk.Image(icon_name="video-display-symbolic", pixel_size=22))
                display = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
                display.append(label(name, "capture-card-title"))
                display.append(label(details, "widget-muted"))
                content.append(display)
                row.set_child(content)
                self.body.append(row)
            self.body.append(button("Back", self.show_choices))
        else:
            self.message("No displays are available.")

    def run(self, action, display=None):
        if self.options.fixture:
            self.message(f"Preview: {action}")
            return
        command = [sys.executable, "-B", str(ROOT / "capture_widget_action.py"), action]
        if display:
            command.extend(("--display", display))
        connection = self.get_display()
        self.close()
        connection.sync()
        try:
            subprocess.Popen(command, start_new_session=True)
        except OSError as error:
            print(f"Capture action could not start: {error}", file=sys.stderr)

    def on_key(self, controller, key, keycode, state):
        if key == Gdk.KEY_Escape and self.select_display:
            self.show_choices()
            return True
        return super().on_key(controller, key, keycode, state)
