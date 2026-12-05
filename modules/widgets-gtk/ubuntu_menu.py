"""Standalone Waybar Ubuntu menu preview."""

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

from popup import Gdk, GLib, Gtk, Layer, LayerPopup, load_style
from gi.repository import Gio, Pango

WIDTH = 296
FIXTURE_WINDOWS = (
    {"address": "0x100", "pid": 120, "class": "Files", "title": "Downloads", "mapped": True},
    {"address": "0x200", "pid": 121, "class": "Text Editor", "title": "Untitled", "mapped": True},
)


@dataclass(frozen=True)
class Action:
    label: str
    icon: str
    command: tuple[str, ...]
    question: str = ""
    danger: bool = False


SETTINGS = Action("Settings", "preferences-system-symbolic", ("gnome-control-center",))
RELOAD = Action("Reload Hyprland", "view-refresh-symbolic", ("hyprctl", "reload"))
POWER = (
    Action("Lock", "system-lock-screen-symbolic", ("loginctl", "lock-session")),
    Action("Suspend", "media-playback-pause-symbolic", ("systemctl", "suspend")),
    Action("Log out", "system-log-out-symbolic", ("hyprctl", "dispatch", "exit"),
           "Log out of this session?"),
    Action("Restart", "system-reboot-symbolic", ("systemctl", "reboot"),
           "Restart this computer?"),
    Action("Power off", "system-shutdown-symbolic", ("systemctl", "poweroff"),
           "Power off this computer?", True),
)


def label(text, style=None, wrap=False):
    item = Gtk.Label(label=text, xalign=0, hexpand=True)
    if style:
        item.add_css_class(style)
    if wrap:
        item.set_wrap(True)
        item.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
    else:
        item.set_ellipsize(Pango.EllipsizeMode.END)
    return item


def window_clients():
    result = subprocess.run(
        ("hyprctl", "-j", "clients"), capture_output=True, text=True, check=True, timeout=1,
    )
    return json.loads(result.stdout)


def window_matches(current, selected):
    return (
        current.get("mapped") is True
        and current.get("address") == selected.get("address")
        and current.get("pid") == selected.get("pid")
        and current.get("class") == selected.get("class")
    )


class UbuntuMenu(LayerPopup):
    def __init__(self, app, options):
        namespace = "notifications" if options.inherit_notification_layer else "desktop-widget-ubuntu-preview"
        if options.toggle:
            namespace = "desktop-widgets"
        super().__init__(app, options, title="Ubuntu menu", preferred_width=WIDTH, left_aligned=True,
                         namespace=namespace)
        self.options = options
        self.confirm_from = "home"

        frame = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        frame.add_css_class("widget-panel")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        content.set_margin_top(10)
        content.set_margin_bottom(10)
        content.set_margin_start(10)
        content.set_margin_end(10)
        frame.append(content)
        self.set_child(frame)

        title = Gtk.Box(spacing=8)
        title.add_css_class("ubuntu-heading")
        logo_path = options.palette.parent / "icons" / "ubuntu-white.svg"
        if not logo_path.is_file():
            logo_path = Path("/usr/share/pixmaps/ubuntu-logo.svg")
        logo = Gtk.Image.new_from_file(str(logo_path))
        logo.set_pixel_size(18)
        title.append(logo)
        title.append(label("Ubuntu", "heading"))
        content.append(title)

        self.status = label("", "ubuntu-status", wrap=True)
        self.status.set_visible(False)

        self.stack = Gtk.Stack(hhomogeneous=False, vhomogeneous=False)
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(110)
        content.append(self.stack)
        content.append(self.status)

        home = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        system = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        system.add_css_class("ubuntu-group")
        settings = self.action_row(SETTINGS)
        system.append(settings)
        system.append(self.action_row(RELOAD))
        system.append(self.row("Force Quit…", "process-stop-symbolic", self.show_picker, danger=True))
        home.append(system)
        for action in POWER:
            home.append(self.action_row(action))
        self.stack.add_named(home, "home")

        self.picker = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        self.stack.add_named(self.picker, "picker")
        self.confirmation = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.stack.add_named(self.confirmation, "confirm")

    def row(self, text, icon_name, callback, *, danger=False):
        items = Gtk.Box(spacing=9)
        icon = Gtk.Image.new_from_icon_name(icon_name)
        icon.set_pixel_size(17)
        items.append(icon)
        items.append(label(text))
        button = Gtk.Button(child=items)
        button.add_css_class("ubuntu-row")
        if danger:
            button.add_css_class("danger")
        button.connect("clicked", lambda _: callback())
        return button

    def action_row(self, action):
        button = self.row(action.label, action.icon, lambda: self.select(action), danger=action.danger)
        button.set_sensitive(self.options.fixture or shutil.which(action.command[0]) is not None)
        return button

    def select(self, action):
        if action.question:
            detail = "Save your work in open applications before continuing."
            self.confirm(action.question, detail, action.label, lambda: self.execute(action), "home")
        else:
            self.execute(action)

    def set_status(self, text):
        self.status.set_text(text)
        self.status.set_visible(bool(text))

    def show(self, page):
        self.set_status("")
        self.stack.set_visible_child_name(page)

    def execute(self, action):
        if self.options.fixture:
            self.show("home")
            self.set_status(f"Preview action: {action.label}")
            return

        env = None
        if action is SETTINGS:
            env = dict(os.environ, XDG_CURRENT_DESKTOP="GNOME")
        try:
            subprocess.Popen(action.command, env=env, start_new_session=True)
        except OSError:
            self.set_status(f"Could not run {action.label}.")
        else:
            self.close()

    def show_picker(self):
        try:
            clients = FIXTURE_WINDOWS if self.options.fixture else window_clients()
        except (OSError, ValueError, subprocess.SubprocessError):
            self.set_status("Could not read the open windows.")
            return

        while child := self.picker.get_first_child():
            self.picker.remove(child)
        self.picker.append(self.row("Back", "go-previous-symbolic", lambda: self.show("home")))
        self.picker.append(label("Force Quit an app", "heading"))
        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                    propagate_natural_height=True, max_content_height=220)
        scroll.set_child(rows)
        self.picker.append(scroll)
        for item in clients:
            address = item.get("address", "")
            if not (item.get("mapped") and re.fullmatch(r"0x[0-9a-fA-F]+", address) and item.get("pid", 0) > 0):
                continue
            name = item.get("class") or item.get("title") or "Application"
            title = item.get("title")
            description = f"{name} · {title}" if title and title != name else name
            rows.append(self.row(description, "application-x-executable-symbolic",
                                 lambda target=item, app=name: self.confirm_kill(target, app)))
        if not rows.get_first_child():
            rows.append(label("No open apps", "ubuntu-status"))
        self.show("picker")

    def confirm_kill(self, selected, name):
        self.confirm(f"Force quit {name}?",
                     "Unsaved changes may be lost in every window owned by this app process.",
                     "Force Quit", lambda: self.force_quit(selected), "picker")

    def force_quit(self, selected):
        if self.options.fixture:
            self.show("picker")
            self.set_status("Preview action: Force Quit")
            return

        try:
            if not any(window_matches(window, selected) for window in window_clients()):
                self.show_picker()
                self.set_status("The selected window has already closed.")
                return
            result = subprocess.run(("hyprctl", "dispatch", "killwindow", f"address:{selected['address']}"),
                                    capture_output=True, text=True, check=True, timeout=1)
            if result.stdout.strip() != "ok":
                self.set_status("Hyprland did not confirm the action.")
                return
        except (OSError, ValueError, subprocess.SubprocessError):
            self.set_status("Could not force quit the selected app.")
            return
        self.close()

    def confirm(self, title, detail, action_label, callback, origin):
        while child := self.confirmation.get_first_child():
            self.confirmation.remove(child)
        self.confirmation.append(label(title, "heading", wrap=True))
        self.confirmation.append(label(detail, "confirmation-copy", wrap=True))
        controls = Gtk.Box(spacing=6, halign=Gtk.Align.END)
        cancel = Gtk.Button(label="Cancel")
        cancel.add_css_class("confirm")
        cancel.connect("clicked", lambda _: self.show(origin))
        controls.append(cancel)
        confirm = Gtk.Button(label=action_label)
        confirm.add_css_class("confirm")
        confirm.add_css_class("danger-action")
        confirm.connect("clicked", lambda _: callback())
        controls.append(confirm)
        self.confirmation.append(controls)
        self.confirm_from = origin
        self.show("confirm")
        if self.is_active():
            cancel.grab_focus()

    def on_key(self, controller, key, keycode, state):
        if key == Gdk.KEY_Escape:
            page = self.stack.get_visible_child_name()
            if page != "home":
                self.show(self.confirm_from if page == "confirm" else "home")
                return True
        return super().on_key(controller, key, keycode, state)


class Preview(Gtk.Application):
    def __init__(self, options):
        if options.prewarm:
            super().__init__(application_id="local.desktop.UbuntuMenu", flags=Gio.ApplicationFlags.IS_SERVICE)
        elif options.toggle:
            super().__init__(application_id="local.desktop.UbuntuMenu")
        else:
            super().__init__(application_id="local.desktop.UbuntuMenuPreview",
                             flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.options = options
        self.startup_error = False
        self.style_loaded = False
        if options.toggle:
            self.set_inactivity_timeout(300_000)

    def do_startup(self):
        Gtk.Application.do_startup(self)
        if self.options.prewarm:
            self.hold()

    def do_activate(self):
        windows = self.get_windows()
        if self.options.toggle and windows:
            windows[0].close()
            return
        try:
            if not Layer.is_supported():
                raise RuntimeError("The compositor does not support GTK 4 Layer Shell")
            if not self.style_loaded:
                load_style(Gdk.Display.get_default(), self.options.palette, "ubuntu.css")
                self.style_loaded = True
            window = UbuntuMenu(self, self.options)
            window.reveal()
            if self.options.seconds:
                GLib.timeout_add_seconds(self.options.seconds, self.close_preview, window)
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            self.startup_error = True
            print(f"Ubuntu menu: {error}", file=sys.stderr)
            self.quit()

    @staticmethod
    def close_preview(window):
        if window.get_visible():
            window.close()
        return GLib.SOURCE_REMOVE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prewarm", action="store_true", help="initialize without opening the menu")
    parser.add_argument("--toggle", action="store_true", help="toggle the menu from Waybar")
    parser.add_argument("--fixture", action="store_true", help="use sample windows and simulate system actions")
    parser.add_argument("--output", help="Hyprland output name")
    parser.add_argument("--anchor-x", type=int, help="horizontal anchor in output-local logical pixels")
    parser.add_argument("--seconds", type=int, default=0, help="automatically close after this many seconds")
    cfg = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    parser.add_argument("--palette", type=Path, default=cfg / "waybar" / "github-dark.css")
    options = parser.parse_args()
    if options.prewarm and (options.fixture or options.output or options.anchor_x is not None or options.seconds):
        parser.error("--prewarm requires live, untimed session mode")
    options.toggle = options.toggle or options.prewarm
    options.inherit_notification_layer = True
    app = Preview(options)
    result = app.run([])
    return 1 if app.startup_error else result


if __name__ == "__main__":
    raise SystemExit(main())
