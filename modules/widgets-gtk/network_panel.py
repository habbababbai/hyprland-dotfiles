"""Compact controls for Wi-Fi managed by NetworkManager."""

import os
import subprocess

from popup import Gtk
from status_common import PollingPanel, button, label


def nmcli(*args):
    return subprocess.check_output(("nmcli", *args), text=True, timeout=3,
                                   env={**os.environ, "LC_ALL": "C"}).strip()


class NetworkPanel(PollingPanel):
    def __init__(self, app, options):
        super().__init__(app, options, "Wi-Fi", 304)
        self.get_child().add_css_class("wifi-panel")
        self.toggle = Gtk.Switch(valign=Gtk.Align.CENTER, sensitive=False)
        self.toggle.set_tooltip_text("Wi-Fi radio")
        self.radio_handler = self.toggle.connect("state-set", self.set_radio)
        self.heading.append(self.toggle)

        current = Gtk.Box(spacing=11)
        current.add_css_class("wifi-current")
        self.icon = Gtk.Image(pixel_size=24)
        current.append(self.icon)
        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3, hexpand=True)
        self.name = label("Checking Wi-Fi…", "wifi-name")
        self.detail = label("", "widget-muted")
        details.append(self.name)
        details.append(self.detail)
        current.append(details)
        self.body.append(current)
        settings = button("Wi-Fi Settings", self.open_settings)
        settings.add_css_class("wifi-settings")
        self.body.append(settings)
        if options.fixture:
            self.update((True, ("Home Wi-Fi", 82)))

    def snapshot(self):
        enabled = nmcli("-t", "-f", "WIFI", "radio") == "enabled"
        if enabled:
            access_points = nmcli("-t", "-e", "no", "-f", "IN-USE,SSID,SIGNAL",
                                  "device", "wifi", "list", "--rescan", "no")
            for line in access_points.splitlines():
                if line.startswith("*:"):
                    name, signal = line[2:].rsplit(":", 1)
                    return enabled, (name or "Hidden network", int(signal))
        return enabled, None

    def update(self, snapshot):
        enabled, connection = snapshot
        with self.toggle.handler_block(self.radio_handler):
            self.toggle.set_state(enabled)
            self.toggle.set_active(enabled)
        self.toggle.set_sensitive(True)
        if connection:
            name, signal = connection
            strength = ("weak", "ok", "good", "excellent")[sum(signal >= limit for limit in (30, 55, 75))]
            self.icon.set_from_icon_name(f"network-wireless-signal-{strength}-symbolic")
            self.name.set_text(name)
            self.detail.set_text(f"Connected · {signal}% signal")
        else:
            icon = "network-wireless-offline" if enabled else "network-wireless-disabled"
            self.icon.set_from_icon_name(f"{icon}-symbolic")
            self.name.set_text("Not connected" if enabled else "Wi-Fi is off")
            self.detail.set_text("Choose a network in Wi-Fi Settings" if enabled else "Turn on Wi-Fi to connect")

    def set_radio(self, _switch, enabled):
        if self.options.fixture:
            self.update((enabled, None))
        elif self.job is None:
            self.toggle.set_sensitive(False)
            self.submit(lambda: nmcli("radio", "wifi", "on" if enabled else "off"))
        return True

    def finish(self, future):
        result = super().finish(future)
        if not self.closing:
            with self.toggle.handler_block(self.radio_handler):
                self.toggle.set_active(self.toggle.get_state())
            self.toggle.set_sensitive(True)
        return result

    def open_settings(self):
        if self.options.fixture:
            return
        try:
            subprocess.Popen(("gnome-control-center", "wifi"), start_new_session=True)
        except OSError:
            self.message("Could not open Wi-Fi Settings.")
        else:
            self.close()
