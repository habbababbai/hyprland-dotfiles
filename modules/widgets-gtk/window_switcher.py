"""Search and activate windows from a centered GTK switcher."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from popup import Gdk, GLib, Gtk, Layer, LayerPopup, load_style
from gi.repository import Gio, GioUnix, Pango

import windows
from windows import Window


WIDTH = 494
FIXTURES = (
    Window("0x10", 101, "Files", "org.gnome.Nautilus", "Downloads",
           0, "HDMI-A-1", 1, "1"),
    Window("0x20", 102, "Firefox", "firefox", "Ubuntu documentation",
           0, "HDMI-A-1", 1, "1", True),
    Window("0x30", 103, "Ghostty", "com.mitchellh.ghostty", "Terminal",
           0, "HDMI-A-1", 2, "2"),
    Window("0x40", 104, "Thunderbird", "org.mozilla.Thunderbird", "Inbox",
           0, "HDMI-A-1", 2, "2"),
    Window("0x50", 105, "Text Editor", "org.gnome.TextEditor", "Project notes",
           1, "eDP-1", 3, "3"),
)


def label(text, style=None):
    item = Gtk.Label(label=text, xalign=0, hexpand=True)
    item.set_ellipsize(Pango.EllipsizeMode.END)
    if style:
        item.add_css_class(style)
    return item


class AppIcons:
    def __init__(self):
        self.by_id = {}
        self.by_name = {}
        self.by_class = {}
        for app in Gio.AppInfo.get_all():
            if app.get_id():
                self.by_id[app.get_id().removesuffix(".desktop").casefold()] = app
            self.by_name[app.get_name().casefold()] = app
            if isinstance(app, GioUnix.DesktopAppInfo) and (name := app.get_startup_wm_class()):
                self.by_class[name.casefold()] = app

    def image(self, window):
        for name in (window.initial_app.casefold(), window.app.casefold()):
            app = self.by_id.get(name) or self.by_class.get(name) or self.by_name.get(name)
            if app and (icon := app.get_icon()):
                image = Gtk.Image.new_from_gicon(icon)
                break
        else:
            image = Gtk.Image.new_from_icon_name("application-x-executable-symbolic")
        image.set_pixel_size(22)
        return image


class WindowSwitcher(LayerPopup):
    def __init__(self, app, options):
        super().__init__(app, options, title="Window switcher", namespace="desktop-widgets",
                         preferred_width=WIDTH)
        Layer.set_anchor(self, Layer.Edge.TOP, False)
        Layer.set_anchor(self, Layer.Edge.LEFT, False)
        Layer.set_margin(self, Layer.Edge.TOP, 0)
        Layer.set_margin(self, Layer.Edge.LEFT, 0)
        Layer.set_exclusive_zone(self, -1)
        # On-demand takes focus on open in Hyprland and lets the backdrop receive clicks.
        Layer.set_keyboard_mode(self, Layer.KeyboardMode.ON_DEMAND)

        self.options = options
        self.entries = ()
        self.cycling = False
        self.results = []
        self.icons = AppIcons()

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        panel.add_css_class("widget-panel")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        content.set_margin_top(16)
        content.set_margin_bottom(14)
        content.set_margin_start(14)
        content.set_margin_end(14)
        panel.append(content)
        self.set_child(panel)
        self.title = label("Switch windows", "heading")
        self.title.set_margin_start(3)
        content.append(self.title)

        self.search = Gtk.SearchEntry(placeholder_text="Search windows or workspaces")
        self.search.add_css_class("switcher-search")
        self.search.connect("changed", lambda _: self.render())
        self.search.connect("activate", lambda _: self.activate_selection())
        self.search.connect("stop-search", lambda _: self.close())
        content.append(self.search)

        scroller = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                      propagate_natural_height=True,
                                      max_content_height=min(480, max(120, self.output_height - 190)))
        self.list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, activate_on_single_click=True)
        self.list.add_css_class("switcher-list")
        self.list.connect("row-activated", lambda _, row: self.activate_row(row))
        scroller.set_child(self.list)
        content.append(scroller)

        self.status = label("", "switcher-status")
        self.status.set_visible(False)
        content.append(self.status)
        self.reload()

    def reveal(self):
        super().reveal()
        self.search.grab_focus()

    def on_pointer(self, _controller, _event):
        return False

    def on_focus_changed(self, *_):
        if self.is_active():
            self.add_css_class("keyboard-active")
        else:
            self.remove_css_class("keyboard-active")

    def reload(self):
        try:
            self.entries = FIXTURES if self.options.fixture else windows.snapshot()
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            self.entries = ()
            self.render()
            self.show_status("Could not read the open windows.")
        else:
            self.render()

    def show_status(self, message):
        self.status.set_label(message)
        self.status.set_visible(bool(message))

    def render(self):
        while row := self.list.get_first_child():
            self.list.remove(row)
        self.results = []
        query = self.search.get_text()
        location = None
        entries = windows.recent_apps(self.entries) if self.cycling else self.entries
        for window in entries:
            if not window.matches_query(query):
                continue
            if not self.cycling and window.location != location:
                location = window.location
                heading = Gtk.ListBoxRow(activatable=False, selectable=False, focusable=False)
                heading.add_css_class("switcher-section")
                heading.set_child(label(location))
                self.list.append(heading)
            row = self.make_row(window)
            self.list.append(row)
            self.results.append(row)
        self.show_status("" if self.results else "No matching windows" if query.strip() else "No open windows")

    def make_row(self, window):
        row = Gtk.ListBoxRow()
        row.window = window
        content = Gtk.Box(spacing=10)
        content.append(self.icons.image(window))
        descriptions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2,
                              hexpand=True, valign=Gtk.Align.CENTER)
        if window.title and window.title != window.app:
            descriptions.append(label(window.title, "switcher-title"))
            descriptions.append(label(window.app, "switcher-app"))
        else:
            descriptions.append(label(window.app, "switcher-title"))
        content.append(descriptions)
        if window.active:
            current = Gtk.Image.new_from_icon_name("object-select-symbolic")
            current.set_pixel_size(15)
            current.set_tooltip_text("Current window")
            current.add_css_class("switcher-current")
            content.append(current)
        row.set_child(content)
        return row

    def cycle(self, step):
        if not self.cycling:
            self.cycling = True
            self.title.set_text("Switch apps")
            self.search.set_placeholder_text("Search open apps")
            if self.search.get_text():
                self.search.set_text("")
            else:
                self.render()
            current = next((row for row in self.results if row.window.active), None)
        else:
            current = self.list.get_selected_row()

        if not self.results:
            return
        if current:
            index = (self.results.index(current) + step) % len(self.results)
        else:
            index = 0 if step > 0 else len(self.results) - 1
        self.list.select_row(self.results[index])
        self.results[index].grab_focus()

    def commit_cycle(self):
        if self.cycling:
            if self.results:
                self.activate_selection()
            else:
                self.close()

    def activate_selection(self):
        if self.results:
            self.activate_row(self.list.get_selected_row() or self.results[0])

    def activate_row(self, row):
        window = getattr(row, "window", None)
        if window is None:
            return
        if self.options.fixture:
            self.show_status(f"Preview selection: {window.title or window.app}")
            return
        try:
            if not windows.is_current(window):
                self.reload()
                self.show_status("The selected window is no longer available.")
                return
        except (OSError, ValueError, subprocess.SubprocessError):
            self.show_status("Could not check the selected window.")
            return

        # Unmap the layer before Hyprland tries to focus a client.
        display = self.get_display()
        self.close()
        display.sync()
        try:
            windows.focus(window)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(f"Window switcher: could not focus window: {error}", file=sys.stderr)

    def on_key(self, controller, key, keycode, state):
        focused = self.get_focus()
        in_search = focused is not None and (focused is self.search or focused.is_ancestor(self.search))
        if in_search and key in (Gdk.KEY_Up, Gdk.KEY_Down) and self.results:
            current = self.list.get_selected_row()
            if current is None:
                index = -1 if key == Gdk.KEY_Down else len(self.results)
            else:
                index = self.results.index(current)
            index += 1 if key == Gdk.KEY_Down else -1
            row = self.results[max(0, min(index, len(self.results) - 1))]
            self.list.select_row(row)
            row.grab_focus()
            return True
        if key == Gdk.KEY_f and state & Gdk.ModifierType.CONTROL_MASK:
            self.search.grab_focus()
            return True
        return super().on_key(controller, key, keycode, state)


class Preview(Gtk.Application):
    def __init__(self, options):
        if options.prewarm:
            super().__init__(application_id="local.desktop.WindowSwitcher", flags=Gio.ApplicationFlags.IS_SERVICE)
        elif options.toggle:
            super().__init__(application_id="local.desktop.WindowSwitcher")
            self.set_inactivity_timeout(300_000)
        else:
            super().__init__(application_id="local.desktop.WindowSwitcherPreview",
                             flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.options = options
        self.initial_cycle = options.cycle
        self.startup_error = False
        self.style_loaded = False

    def do_startup(self):
        Gtk.Application.do_startup(self)
        if self.options.prewarm:
            self.hold()
        for name, handler in (("next", lambda *_: self.activate_cycle(1)),
                              ("previous", lambda *_: self.activate_cycle(-1)),
                              ("commit", self.commit_cycle)):
            action = Gio.SimpleAction.new(name, None)
            action.connect("activate", handler)
            self.add_action(action)

    def commit_cycle(self, *_):
        if opened := self.get_windows():
            opened[0].commit_cycle()

    def activate_cycle(self, step):
        if opened := self.get_windows():
            opened[0].cycle(step)
        else:
            self.open_switcher(step)

    def do_activate(self):
        if self.initial_cycle is not None:
            step = 1 if self.initial_cycle == "next" else -1
            self.initial_cycle = None
            self.activate_cycle(step)
        elif self.options.toggle and (opened := self.get_windows()):
            opened[0].close()
        else:
            self.open_switcher()

    def open_switcher(self, step=None):
        try:
            if not Layer.is_supported():
                raise RuntimeError("The compositor does not support GTK 4 Layer Shell")
            if not self.style_loaded:
                load_style(Gdk.Display.get_default(), self.options.palette, "window-switcher.css")
                self.style_loaded = True
            options = argparse.Namespace(**vars(self.options))
            if step is not None and options.output is None:
                options.output = next((monitor["name"] for monitor in windows.read("monitors")
                                       if monitor.get("focused")), None)
            window = WindowSwitcher(self, options)
            if step is not None:
                window.cycle(step)
            window.reveal()
            if step is not None and (selection := window.list.get_selected_row()):
                selection.grab_focus()
            if self.options.seconds:
                GLib.timeout_add_seconds(self.options.seconds, self.close_preview, window)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            self.startup_error = True
            print(f"Window switcher: {error}", file=sys.stderr)
            self.quit()

    @staticmethod
    def close_preview(window):
        if window.get_visible():
            window.close()
        return GLib.SOURCE_REMOVE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cycle", choices=("next", "previous"), help="start cycling through recent apps")
    parser.add_argument("--prewarm", action="store_true", help="initialize at login without opening a window")
    parser.add_argument("--toggle", action="store_true", help="toggle the switcher from Waybar")
    parser.add_argument("--fixture", action="store_true", help="use sample windows")
    parser.add_argument("--output", help="Hyprland output name")
    parser.add_argument("--seconds", type=int, default=0, help="automatically close after this many seconds")
    cfg = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    parser.add_argument("--palette", type=Path, default=cfg / "waybar" / "github-dark.css")
    options = parser.parse_args()
    if options.prewarm and (options.fixture or options.output or options.seconds or options.cycle):
        parser.error("--prewarm requires live, untimed session mode")
    options.anchor_x = None
    options.toggle = options.toggle or options.prewarm or options.cycle is not None
    app = Preview(options)
    result = app.run([])
    return 1 if app.startup_error else result


if __name__ == "__main__":
    raise SystemExit(main())
