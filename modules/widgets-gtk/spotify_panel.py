"""Spotify and MPRIS transport, presets, and per-player controls."""

import os
from pathlib import Path
import subprocess

from popup import Gdk, GLib, Gtk
from gi.repository import GdkPixbuf
import media_player as media
from desktop_audio import Output

from status_common import PollingPanel, button, label, slider

PRESETS = ("Mini", "Compact", "Large")


def timestamp(seconds):
    minutes, seconds = divmod(max(0, int(seconds)), 60)
    return f"{minutes}:{seconds:02d}"


class SpotifyPanel(PollingPanel):
    def __init__(self, app, options):
        options.center_under_bar = True
        super().__init__(app, options, "Spotify", 408)
        self.media = None
        self.setting_state = False
        self.cover_url = None
        self.device_list = ()
        self.preset_file = Path(os.environ.get("XDG_STATE_HOME", "~/.local/state")).expanduser() / "desktop-widgets/media-preset"
        initial = getattr(options, "preset", None) or self.load_preset()
        self.preset = Gtk.DropDown.new_from_strings(PRESETS)
        self.preset.set_selected(PRESETS.index(initial))
        self.preset.connect("notify::selected", self.change_preset)
        self.heading.append(self.preset)

        self.layout = Gtk.Box(spacing=10)
        self.layout.add_css_class("media-card")
        self.art = Gtk.Overlay(valign=Gtk.Align.CENTER)
        self.art.add_css_class("media-art")
        self.art_placeholder = Gtk.Image.new_from_icon_name("audio-x-generic-symbolic")
        self.art_placeholder.set_pixel_size(26)
        self.art.set_child(self.art_placeholder)
        self.picture = Gtk.Picture(content_fit=Gtk.ContentFit.COVER, can_shrink=True)
        self.art.add_overlay(self.picture)
        self.layout.append(self.art)
        self.details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True,
                               valign=Gtk.Align.CENTER)
        self.track = label("No track playing", "track-title")
        self.track.set_max_width_chars(32)
        self.artist = label("", "widget-muted")
        self.album = label("", "widget-muted")
        for item in (self.track, self.artist, self.album):
            self.details.append(item)
        self.layout.append(self.details)
        self.body.append(self.layout)

        self.transport_row = Gtk.Box(spacing=5, halign=Gtk.Align.CENTER)
        self.previous = button("media-skip-backward-symbolic", lambda: self.transport("Previous"), icon=True)
        self.play = button("media-playback-start-symbolic", lambda: self.transport("PlayPause"), icon=True)
        self.following = button("media-skip-forward-symbolic", lambda: self.transport("Next"), icon=True)
        for widget, title in zip((self.previous, self.play, self.following), ("Previous", "Play / pause", "Next")):
            widget.set_tooltip_text(title)
            self.transport_row.append(widget)
        self.body.append(self.transport_row)

        self.progress = Gtk.Box(spacing=6)
        self.elapsed = label("0:00", "widget-muted")
        self.total = label("0:00", "widget-muted")
        self.position = slider(100, self.seek)
        for item in (self.elapsed, self.position, self.total):
            self.progress.append(item)
        self.body.append(self.progress)

        self.modes = Gtk.Box(spacing=7, halign=Gtk.Align.CENTER)
        self.shuffle = button("Shuffle off", self.change_shuffle)
        self.repeat = button("Repeat off", self.change_repeat)
        self.modes.append(self.shuffle)
        self.modes.append(self.repeat)
        self.body.append(self.modes)

        self.output_area = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        level = Gtk.Box(spacing=6)
        level.append(label("Player volume"))
        self.level = slider(100, self.volume)
        level.append(self.level)
        self.output_area.append(level)
        self.output = Gtk.DropDown()
        self.output.set_hexpand(True)
        self.output.connect("notify::selected", self.change_output)
        self.output_area.append(self.output)
        self.body.append(self.output_area)
        self.tint = Gtk.CssProvider()
        self.layout.get_style_context().add_provider(self.tint, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
        self.change_preset()

        if options.fixture:
            fixture = media.Media(
                "org.mpris.MediaPlayer2.spotify", "Night Drive", "The Sample Sessions",
                "City Lights", "", "/test/track", 218, 78, True, True, True, True, True, False,
                "None", 0.62, (19,), (Output(1, "headphones", "Headphones", 60, False),
                Output(2, "hdmi", "HDMI output", 70, False)), 1,
            )
            self.update((fixture, None))
        else:
            self.update((None, None))

    def load_preset(self):
        try:
            if not self.options.fixture:
                value = self.preset_file.read_text().strip()
                if value in PRESETS:
                    return value
        except OSError:
            pass
        return "Compact"

    def change_preset(self, *_):
        index = self.preset.get_selected()
        size = (42, 96, 218)[index]
        self.layout.set_orientation(Gtk.Orientation.VERTICAL if index == 2 else Gtk.Orientation.HORIZONTAL)
        self.art.set_halign(Gtk.Align.CENTER if index == 2 else Gtk.Align.START)
        self.art.set_size_request(size, size)
        transport_parent = self.transport_row.get_parent()
        if index == 0 and transport_parent is not self.layout:
            transport_parent.remove(self.transport_row)
            self.layout.append(self.transport_row)
        elif index != 0 and transport_parent is not self.body:
            transport_parent.remove(self.transport_row)
            self.body.insert_child_after(self.transport_row, self.layout)
        self.previous.set_visible(index != 0)
        self.album.set_visible(index != 0)
        self.progress.set_visible(index != 0)
        self.modes.set_visible(index != 0)
        self.output_area.set_visible(index == 2)
        if not self.options.fixture:
            try:
                self.preset_file.parent.mkdir(parents=True, exist_ok=True)
                self.preset_file.write_text(PRESETS[index] + "\n")
            except OSError:
                pass

    def snapshot(self):
        try:
            return media.snapshot()
        except (GLib.Error, subprocess.SubprocessError):
            return None, None

    def update(self, snapshot):
        current, image = snapshot
        self.media = current
        self.setting_state = True
        self.track.set_text((current.title or "No track playing") if current else "No player available")
        self.artist.set_text(current.artist if current else "")
        self.album.set_text(current.album if current else "")
        self.play.set_icon_name("media-playback-pause-symbolic" if current and current.playing
                                else "media-playback-start-symbolic")
        self.play.set_sensitive(bool(current and current.can_control))
        self.previous.set_sensitive(bool(current and current.previous))
        self.following.set_sensitive(bool(current and current.following))
        self.position.set_sensitive(bool(current and current.can_seek and current.duration and current.track))
        self.level.set_sensitive(bool(current and current.volume is not None))
        self.shuffle.set_sensitive(bool(current and current.shuffle is not None))
        self.repeat.set_sensitive(bool(current and current.repeat is not None))
        if current:
            if "seek" not in self.debounced:
                self.position.set_value(min(100, 100 * current.position / current.duration) if current.duration else 0)
                self.elapsed.set_text(timestamp(current.position))
            self.total.set_text(timestamp(current.duration))
            if current.volume is not None and "volume" not in self.debounced:
                self.level.set_value(round(current.volume * 100))
            self.shuffle.set_label("Shuffle on" if current.shuffle else "Shuffle off")
            mode = {"Track": "Repeat track", "Playlist": "Repeat all"}
            self.repeat.set_label(mode.get(current.repeat, "Repeat off"))
        else:
            self.elapsed.set_text("0:00")
            self.total.set_text("0:00")
        self.update_output(current)
        self.update_art(current.art_url if current else "", image)
        self.setting_state = False

    def update_art(self, url, image):
        if url == self.cover_url:
            return
        self.cover_url = url
        self.picture.set_paintable(None)
        self.layout.remove_css_class("media-tinted")
        if not image:
            return
        try:
            loader = GdkPixbuf.PixbufLoader()
            loader.connect("size-prepared", lambda source, w, h: source.set_size(
                max(1, min(w, 256)), max(1, min(h, 256))))
            loader.write(image)
            loader.close()
            art = loader.get_pixbuf()
            self.picture.set_paintable(Gdk.Texture.new_for_pixbuf(art))
            tiny = art.scale_simple(1, 1, GdkPixbuf.InterpType.BILINEAR)
            red, green, blue = tiny.get_pixels()[:3]
            self.tint.load_from_string(
                f".media-tinted {{ background-color: rgba({red // 3}, {green // 3}, {blue // 3}, 0.8); }}")
            self.layout.add_css_class("media-tinted")
        except (GLib.Error, ValueError):
            return

    def update_output(self, current):
        entries = current.outputs if current else ()
        if entries != self.device_list:
            self.device_list = entries
            names = ["Choose player output", *(entry.description for entry in entries)]
            self.output.set_model(Gtk.StringList.new(names))
        route = next((index + 1 for index, entry in enumerate(entries) if entry.index == current.route), 0)
        self.output.set_selected(route)
        self.output.set_sensitive(bool(entries))

    def transport(self, name):
        if current := self.media:
            self.submit(lambda: media.action(current.service, name))

    def change_shuffle(self):
        if (current := self.media) and current.shuffle is not None:
            self.submit(lambda: media.setting(current.service, "Shuffle", "b", not current.shuffle))

    def change_repeat(self):
        if (current := self.media) and current.repeat is not None:
            mode = {"None": "Playlist", "Playlist": "Track", "Track": "None"}.get(current.repeat, "None")
            self.submit(lambda: media.setting(current.service, "LoopStatus", "s", mode))

    def seek(self, slider):
        if self.setting_state or not (current := self.media) or not current.can_seek or not current.track:
            return
        seconds = current.duration * slider.get_value() / 100
        self.elapsed.set_text(timestamp(seconds))
        self.debounce("seek", lambda: media.seek(current.service, current.track, seconds))

    def volume(self, slider):
        if self.setting_state or not (current := self.media) or current.volume is None:
            return
        value = slider.get_value() / 100
        self.debounce("volume", lambda: media.setting(current.service, "Volume", "d", value))

    def change_output(self, *_):
        index = self.output.get_selected()
        if self.setting_state or not (current := self.media) or not 1 <= index <= len(self.device_list):
            return
        output = self.device_list[index - 1]
        if output.index != current.route:
            self.submit(lambda: media.move_streams(current.streams, output.name))
