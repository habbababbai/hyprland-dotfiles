"""Waybar entry point for audio, calendar and Spotify."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from popup import Gdk, GLib, Layer, Gtk, load_style
from gi.repository import Gio

from audio_panel import AudioPanel
from calendar_panel import CalendarPanel
from capture_panel import CapturePanel
from spotify_panel import SpotifyPanel, PRESETS
from network_panel import NetworkPanel
from tray_panel import TrayPanel
from status_common import PollingPanel
from window_menu import WindowMenu


WIDGETS = {
    "window": ("WindowMenu", WindowMenu),
    "capture": ("CapturePanel", CapturePanel),
    "tray": ("TrayPanel", TrayPanel),
    "network": ("NetworkPanel", NetworkPanel),
    "audio": ("AudioPanel", AudioPanel),
    "calendar": ("CalendarPanel", CalendarPanel),
    "spotify": ("SpotifyPanel", SpotifyPanel),
}


class Preview(Gtk.Application):
    def __init__(self, options):
        name, self.panel_class = WIDGETS[options.widget]
        if options.toggle:
            super().__init__(application_id=f"local.desktop.{name}")
            self.set_inactivity_timeout(300_000)
        else:
            super().__init__(application_id=f"local.desktop.{name}Preview",
                             flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.options = options
        self.startup_error = False
        self.style_loaded = False

    def do_activate(self):
        if self.options.toggle and (windows := self.get_windows()):
            windows[0].close()
            return
        try:
            if not Layer.is_supported():
                raise RuntimeError("The compositor does not support GTK 4 Layer Shell")
            if not self.style_loaded:
                load_style(Gdk.Display.get_default(), self.options.palette, "status-widgets.css")
                self.style_loaded = True
            panel = self.panel_class(self, self.options)
            if isinstance(panel, PollingPanel):
                panel.start_polling()
            else:
                panel.reveal()
            if self.options.seconds:
                GLib.timeout_add_seconds(self.options.seconds, self.close_preview, panel)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            self.startup_error = True
            print(f"{self.options.widget}: {error}", file=sys.stderr)
            self.quit()

    @staticmethod
    def close_preview(panel):
        if not panel.closing:
            panel.close()
        return GLib.SOURCE_REMOVE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("widget", choices=WIDGETS)
    parser.add_argument("--toggle", action="store_true", help="toggle the panel from Waybar")
    parser.add_argument("--fixture", action="store_true", help="use sample data and disable changes")
    parser.add_argument("--output", help="Hyprland output for the panel")
    parser.add_argument("--anchor-x", type=int, help="horizontal anchor in output-local logical pixels")
    parser.add_argument("--seconds", type=int, default=0, help="automatically close the preview")
    parser.add_argument("--preset", choices=PRESETS)
    cfg = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    parser.add_argument("--palette", type=Path, default=cfg / "waybar" / "github-dark.css")
    options = parser.parse_args()
    app = Preview(options)
    result = app.run([])
    return 1 if app.startup_error else result


if __name__ == "__main__":
    raise SystemExit(main())
