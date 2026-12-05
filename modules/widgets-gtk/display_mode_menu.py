"""Centered GTK chooser for Hyprland display modes."""

import argparse
import json
import math
import os
from pathlib import Path
import sys
import time

from popup import Gdk, GLib, Gtk, Layer, LayerPopup, load_style
from gi.repository import Gio


HERE = Path(__file__).resolve().parent
MODES = {
    "Extend": ("Use both displays as one desktop", "video-joined-displays-symbolic"),
    "Internal only": ("Use the laptop display", "computer-symbolic"),
    "External only": ("Use the external display", "video-display-symbolic"),
    "Duplicate": ("Show the same desktop on both displays", "edit-copy-symbolic"),
}


def label(text, style, *, wrap=False):
    item = Gtk.Label(label=text, xalign=0, hexpand=True, wrap=wrap)
    item.add_css_class(style)
    return item


class DisplayMenu(LayerPopup):
    def __init__(self, app, options, prompt):
        super().__init__(app, options, title="Display mode", namespace="desktop-widgets", preferred_width=418)
        Layer.set_anchor(self, Layer.Edge.TOP, False)
        Layer.set_anchor(self, Layer.Edge.LEFT, False)
        Layer.set_margin(self, Layer.Edge.TOP, 0)
        Layer.set_margin(self, Layer.Edge.LEFT, 0)
        Layer.set_exclusive_zone(self, -1)
        Layer.set_keyboard_mode(self, Layer.KeyboardMode.ON_DEMAND)
        self.app = app
        self.prompt = prompt
        self.timer = 0

        frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        frame.add_css_class("widget-panel")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        content.set_margin_top(16)
        content.set_margin_bottom(14)
        content.set_margin_start(14)
        content.set_margin_end(14)
        frame.append(content)
        self.set_child(frame)
        self.first_control = self.make_confirm(content) if prompt["deadline"] is not None else self.make_choices(content)

    def make_choices(self, content):
        content.append(label("Display mode", "heading"))
        rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, activate_on_single_click=True)
        rows.add_css_class("switcher-list")
        rows.connect("row-activated", lambda _, row: self.app.answer(row.choice))
        content.append(rows)
        selected = None

        for choice in self.prompt["choices"]:
            description, icon = MODES[choice]
            row = Gtk.ListBoxRow()
            row.choice = choice
            main = Gtk.Box(spacing=10)
            image = Gtk.Image.new_from_icon_name(icon)
            image.set_pixel_size(21)
            main.append(image)
            detail = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3, hexpand=True)
            detail.append(label(choice, "switcher-title"))
            detail.append(label(description, "switcher-app"))
            main.append(detail)
            if choice == self.prompt["current"]:
                selected = row
                current = Gtk.Image.new_from_icon_name("object-select-symbolic")
                current.add_css_class("switcher-current")
                current.set_tooltip_text("Current mode")
                main.append(current)
            row.set_child(main)
            rows.append(row)
        initial = selected or rows.get_first_child()
        if initial:
            rows.select_row(initial)
        return initial

    def make_confirm(self, content):
        content.append(label("Keep this display mode?", "heading", wrap=True))
        content.append(label(self.prompt["current"], "switcher-title"))
        self.countdown = label("", "switcher-app")
        content.append(self.countdown)

        actions = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        revert = Gtk.Button(label="Revert")
        revert.connect("clicked", lambda _: self.app.answer("Revert"))
        actions.append(revert)
        keep = Gtk.Button(label="Keep changes")
        keep.connect("clicked", lambda _: self.app.answer("Keep this display mode"))
        actions.append(keep)
        content.append(actions)
        self.timer = GLib.timeout_add(200, self.update_countdown)
        return revert

    def update_countdown(self):
        remaining = max(0, math.ceil(self.prompt["deadline"] - time.monotonic()))
        self.countdown.set_text(f"Reverting in {remaining} seconds.")
        if remaining == 0:
            self.timer = 0
            self.close()
            return GLib.SOURCE_REMOVE
        return GLib.SOURCE_CONTINUE

    def reveal(self):
        if self.prompt["deadline"] is not None:
            self.update_countdown()
        super().reveal()
        if self.first_control:
            self.first_control.grab_focus()

    def on_close(self, *_):
        super().on_close(*_)
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = 0
        self.app.panel_closed(self)
        return False


class Preview(Gtk.Application):
    def __init__(self, options):
        if options.toggle:
            super().__init__(application_id="local.desktop.DisplayMode")
        else:
            super().__init__(application_id="local.desktop.DisplayModePreview",
                             flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.options = options
        self.panel = None
        self.pending = None
        self.worker = None
        self.held = False
        self.startup_error = False

    def do_activate(self):
        if self.held:
            if self.panel:
                self.panel.close()
            return
        try:
            if not Layer.is_supported():
                raise RuntimeError("The compositor does not support GTK 4 Layer Shell")
            display = Gdk.Display.get_default()
            load_style(display, self.options.palette, "window-switcher.css")
            flags = Gio.SubprocessFlags.STDIN_PIPE | Gio.SubprocessFlags.STDOUT_PIPE
            command = [sys.executable, "-B", str(HERE / "display_mode_worker.py")]
            if self.options.fixture:
                command.append("--fixture")
            self.worker = Gio.Subprocess.new(command, flags)
            self.stream = Gio.DataInputStream.new(self.worker.get_stdout_pipe())
            self.hold()
            self.held = True
            self.read_prompt()
            if self.options.seconds:
                GLib.timeout_add_seconds(self.options.seconds, self.stop_preview)
        except (OSError, RuntimeError, GLib.Error) as error:
            self.fail(error)

    def read_prompt(self):
        self.stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self.on_prompt)

    def on_prompt(self, stream, result):
        try:
            line, _ = stream.read_line_finish_utf8(result)
            if line is None:
                self.worker.wait_check_async(None, self.worker_exited)
                return
            prompt = json.loads(line)
            options = argparse.Namespace(**vars(self.options))
            if prompt["deadline"] is not None:
                options.output = None
            self.pending = prompt
            self.panel = DisplayMenu(self, options, prompt)
            self.panel.reveal()
            self.read_prompt()
        except (ValueError, KeyError, RuntimeError, OSError, GLib.Error) as error:
            self.fail(error)

    def worker_exited(self, worker, result):
        try:
            worker.wait_check_finish(result)
        except GLib.Error as error:
            self.fail(error)
        else:
            self.finish()

    def answer(self, selection):
        if self.pending is None:
            return

        prompt, self.pending = self.pending, None
        panel, self.panel = self.panel, None
        if panel and not panel.closing:
            panel.close()
        try:
            self.worker.get_stdin_pipe().write_all(f"{selection or ''}\n".encode(), None)
        except GLib.Error as error:
            self.fail(error)
            return
        if (selection is None or selection == prompt["current"] or prompt["deadline"] is not None):
            self.finish()

    def panel_closed(self, panel):
        if self.panel is panel:
            self.answer(None)

    def stop_preview(self):
        if self.panel:
            self.panel.close()
        else:
            self.finish()
        return GLib.SOURCE_REMOVE

    def fail(self, error):
        self.startup_error = True
        print(f"Display menu: {error}", file=sys.stderr)
        self.finish()

    def finish(self):
        self.pending = None
        if panel := self.panel:
            self.panel = None
            panel.close()
        if self.worker and (stdin := self.worker.get_stdin_pipe()) and not stdin.is_closed():
            try:
                stdin.close(None)
            except GLib.Error:
                pass
        if self.held:
            self.held = False
            self.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--toggle", action="store_true", help="open or cancel from the display shortcut")
    parser.add_argument("--fixture", action="store_true", help="simulate all display changes")
    parser.add_argument("--output", help="Hyprland output for the initial picker")
    parser.add_argument("--seconds", type=int, default=0, help="automatically close the preview")
    cfg = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    parser.add_argument("--palette", type=Path, default=cfg / "waybar" / "github-dark.css")
    options = parser.parse_args()
    options.anchor_x = None
    app = Preview(options)
    result = app.run([])
    return 1 if app.startup_error else result


if __name__ == "__main__":
    raise SystemExit(main())
