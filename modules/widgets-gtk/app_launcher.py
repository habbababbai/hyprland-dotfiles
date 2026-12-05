"""Centered GTK application launcher preview."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from popup import Gdk, GLib, Gtk, Layer, LayerPopup, load_style
from gi.repository import Gio, Pango

import applications
from windows import read as hyprland_query


WIDTH = 494
FIXTURE_DATA = (
    ("Calculator", "Calculate expressions", "org.gnome.Calculator"),
    ("Files", "Browse folders and files", "org.gnome.Nautilus"),
    ("Firefox", "Web browser", "firefox"),
    ("Ghostty", "Terminal", "com.mitchellh.ghostty"),
    ("Settings", "System preferences", "org.gnome.Settings"),
    ("Text Editor", "Edit plain text", "org.gnome.TextEditor"),
    ("Thunderbird", "Mail and calendar", "thunderbird"),
)


def make_label(text, style):
    label = Gtk.Label(label=text, xalign=0, hexpand=True)
    label.set_ellipsize(Pango.EllipsizeMode.END)
    label.add_css_class(style)
    return label


class Launcher(LayerPopup):
    def __init__(self, app, options):
        super().__init__(app, options, title="Applications", namespace="desktop-widgets", preferred_width=WIDTH)
        Layer.set_anchor(self, Layer.Edge.TOP, False)
        Layer.set_anchor(self, Layer.Edge.LEFT, False)
        Layer.set_margin(self, Layer.Edge.TOP, 0)
        Layer.set_margin(self, Layer.Edge.LEFT, 0)
        Layer.set_exclusive_zone(self, -1)
        Layer.set_keyboard_mode(self, Layer.KeyboardMode.ON_DEMAND)
        self.options = options
        self.entries = [
            applications.Application(name, description, icon, Gio.ThemedIcon.new(icon))
            for name, description, icon in FIXTURE_DATA
        ] if options.fixture else applications.installed()
        self.rows = []

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        panel.add_css_class("widget-panel")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        content.set_margin_top(16)
        content.set_margin_bottom(14)
        content.set_margin_start(14)
        content.set_margin_end(14)
        panel.append(content)
        self.set_child(panel)
        title = make_label("Applications", "heading")
        title.set_margin_start(3)
        content.append(title)

        self.search = Gtk.SearchEntry(placeholder_text="Search applications")
        self.search.add_css_class("switcher-search")
        self.search.connect("changed", lambda _: self.render())
        self.search.connect("activate", lambda _: self.activate_selection())
        self.search.connect("stop-search", lambda _: self.close())
        content.append(self.search)

        self.scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True,
                                         propagate_natural_height=True,
                                         max_content_height=min(390, max(120, self.output_height - 190)))
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, activate_on_single_click=True)
        self.list.add_css_class("switcher-list")
        self.list.connect("row-activated", lambda _, row: self.launch(row.app))
        self.scroll.set_child(self.list)
        content.append(self.scroll)

        self.status = make_label("", "switcher-status")
        self.status.set_visible(False)
        content.append(self.status)
        self.render()

    def on_pointer(self, _controller, _event):
        return False

    def on_focus_changed(self, *_):
        if self.is_active():
            self.add_css_class("keyboard-active")
        else:
            self.remove_css_class("keyboard-active")

    def reveal(self):
        super().reveal()
        self.search.grab_focus()

    def render(self):
        while row := self.list.get_first_child():
            self.list.remove(row)
        self.rows = []
        matches = applications.results(self.entries, self.search.get_text())
        for entry in matches:
            row = self.make_row(entry)
            self.rows.append(row)
            self.list.append(row)
        self.scroll.get_vadjustment().set_value(0)
        if self.rows:
            self.list.select_row(self.rows[0])
        self.show_status("" if matches else "No matching applications")

    def make_row(self, entry):
        row = Gtk.ListBoxRow()
        row.app = entry
        image = Gtk.Image.new_from_gicon(entry.icon) if entry.icon else Gtk.Image.new_from_icon_name(
            "application-x-executable-symbolic")
        image.set_pixel_size(24)
        line = Gtk.Box(spacing=11)
        line.append(image)

        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2,
                          hexpand=True, valign=Gtk.Align.CENTER)
        details.append(make_label(entry.name, "switcher-title"))
        if entry.description and entry.description.casefold() != entry.name.casefold():
            details.append(make_label(entry.description, "switcher-app"))
        line.append(details)
        row.set_child(line)
        return row

    def show_status(self, message):
        self.status.set_text(message)
        self.status.set_visible(bool(message))

    def activate_selection(self):
        if row := self.list.get_selected_row():
            self.launch(row.app)

    def launch(self, entry):
        if self.options.fixture:
            self.show_status(f"Preview launch: {entry.name}")
            return

        context = self.get_display().get_app_launch_context()
        # The menu needs layer-shell interposition, but launched apps use their own Wayland stack.
        layer_shell, _, other_preloads = os.environ.get("LD_PRELOAD", "").partition(":")
        if layer_shell == "libgtk4-layer-shell.so.0":
            if other_preloads:
                context.setenv("LD_PRELOAD", other_preloads)
            else:
                context.unsetenv("LD_PRELOAD")
        try:
            launched = entry.app_info.launch([], context)
        except GLib.Error as error:
            launched = False
            print(f"App launcher: {error.message}", file=sys.stderr)
        if launched:
            self.close()
        else:
            self.show_status(f"Could not open {entry.name}.")

    def on_key(self, controller, key, keycode, state):
        focused = self.get_focus()
        in_search = focused is not None and (focused is self.search or focused.is_ancestor(self.search))
        if in_search and key in (Gdk.KEY_Up, Gdk.KEY_Down) and self.rows:
            row = self.list.get_selected_row()
            current = self.rows.index(row) if row else 0
            next_index = max(0, min(len(self.rows) - 1, current + (1 if key == Gdk.KEY_Down else -1)))
            next_row = self.rows[next_index]
            self.list.select_row(next_row)
            success, bounds = next_row.compute_bounds(self.list)
            if success:
                y = bounds.get_y()
                self.scroll.get_vadjustment().clamp_page(y, y + bounds.get_height())
            return True
        if key == Gdk.KEY_f and state & Gdk.ModifierType.CONTROL_MASK:
            self.search.grab_focus()
            return True
        return super().on_key(controller, key, keycode, state)


class Preview(Gtk.Application):
    def __init__(self, options):
        if options.prewarm:
            super().__init__(application_id="local.desktop.AppLauncher", flags=Gio.ApplicationFlags.IS_SERVICE)
        elif options.toggle:
            super().__init__(application_id="local.desktop.AppLauncher")
            self.set_inactivity_timeout(300_000)
        else:
            super().__init__(application_id="local.desktop.AppLauncherPreview",
                             flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.options = options
        self.startup_error = False
        self.style_loaded = False

    def do_startup(self):
        Gtk.Application.do_startup(self)
        if self.options.prewarm:
            self.hold()

    def do_activate(self):
        if self.options.toggle and (opened := self.get_windows()):
            opened[0].close()
            return
        try:
            if not Layer.is_supported():
                raise RuntimeError("The compositor does not support GTK 4 Layer Shell")
            if not self.style_loaded:
                load_style(Gdk.Display.get_default(), self.options.palette, "window-switcher.css")
                self.style_loaded = True
            options = argparse.Namespace(**vars(self.options))
            if options.toggle and options.output is None:
                options.output = next((monitor["name"] for monitor in hyprland_query("monitors")
                                       if monitor.get("focused")), None)
            window = Launcher(self, options)
            window.reveal()
            if self.options.seconds:
                GLib.timeout_add_seconds(self.options.seconds, self.close_preview, window)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            self.startup_error = True
            print(f"App launcher: {error}", file=sys.stderr)
            self.quit()

    @staticmethod
    def close_preview(window):
        if window.get_visible():
            window.close()
        return GLib.SOURCE_REMOVE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prewarm", action="store_true", help="initialize at login without opening a window")
    parser.add_argument("--toggle", action="store_true", help="toggle the app launcher from Hyprland")
    parser.add_argument("--fixture", action="store_true", help="use sample applications and simulate launching")
    parser.add_argument("--output", help="Hyprland output name")
    parser.add_argument("--seconds", type=int, default=0, help="automatically close after this many seconds")
    cfg = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    parser.add_argument("--palette", type=Path, default=cfg / "waybar" / "github-dark.css")
    options = parser.parse_args()
    if options.prewarm and (options.fixture or options.output or options.seconds):
        parser.error("--prewarm requires live, untimed session mode")
    options.anchor_x = None
    options.toggle = options.toggle or options.prewarm
    app = Preview(options)
    result = app.run([])
    return 1 if app.startup_error else result


if __name__ == "__main__":
    raise SystemExit(main())
