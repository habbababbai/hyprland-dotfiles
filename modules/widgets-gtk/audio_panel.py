"""Volume, mute, and default output controls."""

import subprocess

from popup import Gtk
from status_common import PollingPanel, button, label, slider
import desktop_audio as audio


class AudioPanel(PollingPanel):
    def __init__(self, app, options):
        super().__init__(app, options, "Audio", 342)
        self.updating = False
        self.entries = ()
        self.level = label("0%", "widget-muted")
        self.mute = button("audio-volume-high-symbolic", lambda: self.submit(audio.mute), icon=True)
        self.mute.set_tooltip_text("Mute or unmute audio")
        self.volume = slider(100, self.volume_changed)
        line = Gtk.Box(spacing=8)
        for control in (self.mute, self.volume, self.level):
            line.append(control)
        self.body.append(line)

        self.body.append(label("Output", "section-heading"))
        self.device_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, activate_on_single_click=True)
        self.device_list.add_css_class("switcher-list")
        self.device_list.add_css_class("compact-rows")
        self.device_list.connect("row-activated", lambda _, row: self.select(row.output_name))
        devices = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                     propagate_natural_height=True, max_content_height=220)
        devices.set_child(self.device_list)
        self.body.append(devices)
        self.body.append(button("Open sound mixer", self.mixer))
        if options.fixture:
            self.update(("headphones", (
                audio.Output(21, "headphones", "Headphones", 53, False),
                audio.Output(22, "hdmi", "HDMI output", 74, False),
            )))

    def snapshot(self):
        return audio.snapshot()

    def volume_changed(self, control):
        if self.updating:
            return
        percent = round(control.get_value())
        self.level.set_text(f"{percent}%")
        self.debounce("volume", lambda: audio.volume(percent))

    def select(self, name):
        self.submit(lambda: audio.select(name))

    def update(self, snapshot):
        default, outputs = snapshot
        current = next((output for output in outputs if output.name == default), None)
        self.updating = True
        self.volume.set_sensitive(current is not None)
        self.mute.set_sensitive(current is not None)
        if current:
            if "volume" not in self.debounced:
                self.volume.set_value(min(100, current.volume))
                self.level.set_text(f"{current.volume}%")
            icon = "audio-volume-muted-symbolic" if current.muted else "audio-volume-high-symbolic"
            self.mute.set_icon_name(icon)
        self.updating = False
        entries = tuple((output.name, output.description, output.name == default) for output in outputs)
        if entries != self.entries:
            self.entries = entries
            while row := self.device_list.get_first_child():
                self.device_list.remove(row)
            for name, description, selected in entries:
                row = Gtk.ListBoxRow()
                row.output_name = name
                line = Gtk.Box(spacing=8)
                line.append(label(description, expand=True))
                if selected:
                    line.append(Gtk.Image.new_from_icon_name("object-select-symbolic"))
                row.set_child(line)
                self.device_list.append(row)
        if not outputs:
            self.message("No audio outputs")

    def mixer(self):
        if self.options.fixture:
            return
        try:
            subprocess.Popen(("pavucontrol", "--tab=3"), start_new_session=True)
        except OSError:
            self.message("Could not open the sound mixer.")
        else:
            self.close()
