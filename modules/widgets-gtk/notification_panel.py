"""Standalone GTK 4 preview for the Waybar notification history panel."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby
import os
from pathlib import Path
import subprocess
import sys

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gdk, Gio, GioUnix, GLib, Gtk, Gtk4LayerShell as Layer, Pango

import mako
from dataclasses import replace

from notification_badge import pending, record_dismissal
from popup import LayerPopup, load_style


HERE = Path(__file__).resolve().parent
NAMESPACE = "desktop-widget-notification-preview"
WIDTH = 396
FIXTURES = mako.Snapshot((
    mako.Notice(1, "Screen Capture", "Screenshot saved", "The captured region is ready to copy.",
                "applets-screenshooter", active=True, actions=(("open", "Open"), ("copy", "Copy"))),
    mako.Notice(2, "System", "Battery critically low", "Connect to power to keep working.",
                "battery-caution", urgency=2),
    mako.Notice(3, "Files", "Transfer complete", "12 files copied to Downloads.",
                "org.gnome.Nautilus"),
    mako.Notice(4, "Thunderbird", "Project update", "Marta sent a new message.",
                "thunderbird"),
    mako.Notice(5, "Thunderbird", "Meeting notes", "Aneta sent a new message.",
                "thunderbird"),
))


def make_label(text, style=None, lines=1):
    label = Gtk.Label(label=text, xalign=0)
    label.set_ellipsize(Pango.EllipsizeMode.END)
    if lines > 1:
        label.set_wrap(True)
        label.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
        label.set_lines(lines)
    if style:
        label.add_css_class(style)
    return label


def make_button(text, callback, style=None):
    button = Gtk.Button(label=text)
    button.connect("clicked", lambda _: callback())
    if style:
        button.add_css_class(style)
    return button


def desktop_app_for(notice):
    entry = notice.desktop_entry.removesuffix(".desktop")
    if entry and "/" not in entry:
        try:
            return GioUnix.DesktopAppInfo.new(entry + ".desktop")
        except TypeError:
            pass

    sender = notice.sender.casefold()
    apps = [app for app in Gio.AppInfo.get_all() if app.get_id() and (
        app.get_id().removesuffix(".desktop").casefold() == sender
        or app.get_name().casefold() == sender
    )]
    return apps[0] if len(apps) == 1 else None


def icon_for(notice, app, display):
    theme = Gtk.IconTheme.get_for_display(display)
    icon = notice.icon
    path = Path(icon) if icon.startswith("/") else None
    if path and path.is_file():
        image = Gtk.Image.new_from_file(str(path))
    elif icon and not path and theme.has_icon(icon):
        image = Gtk.Image.new_from_icon_name(icon)
    elif app and app.get_icon():
        image = Gtk.Image.new_from_gicon(app.get_icon())
    else:
        image = Gtk.Image.new_from_icon_name("preferences-system-notifications-symbolic")
    image.set_pixel_size(18)
    image.set_valign(Gtk.Align.START)
    image.add_css_class("app-icon")
    return image


class HistoryPanel(LayerPopup):
    def __init__(self, app, options):
        namespace = "notifications" if options.inherit_notification_layer else NAMESPACE
        if options.toggle:
            namespace = "desktop-widgets"
        super().__init__(app, options, title="Notifications", preferred_width=WIDTH,
                         namespace=namespace)
        self.options = options
        self.snapshot = None
        self.grouped = True
        self.collapsed = set()
        self.sender_apps = {}
        self.job = None
        self.executor = ThreadPoolExecutor(max_workers=1)
        self.refresh_timer = 0
        self.close_timer = 0

        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=11)
        panel.add_css_class("widget-panel")
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=11)
        content.set_margin_top(15)
        content.set_margin_bottom(14)
        content.set_margin_start(15)
        content.set_margin_end(15)
        panel.append(content)
        self.set_child(panel)

        heading = Gtk.Box(spacing=10)
        title = make_label("Notifications", "heading")
        title.set_hexpand(True)
        heading.append(title)
        heading.append(make_label("Do Not Disturb", "muted"))
        self.dnd = Gtk.Switch(valign=Gtk.Align.CENTER)
        self.dnd.update_property([Gtk.AccessibleProperty.LABEL], ["Do Not Disturb"])
        self.dnd.connect("state-set", self.set_dnd)
        heading.append(self.dnd)
        content.append(heading)

        toolbar = Gtk.Box(spacing=6)
        toolbar.add_css_class("history-toolbar")
        tabs = Gtk.Box(spacing=2)
        tabs.add_css_class("segmented")
        grouped = Gtk.ToggleButton(label="Grouped", active=True)
        timeline = Gtk.ToggleButton(label="Timeline", group=grouped)
        for tab, value in ((grouped, True), (timeline, False)):
            tab.connect("toggled", self.set_grouped, value)
            tabs.append(tab)
        toolbar.append(tabs)
        spacer = Gtk.Box(hexpand=True)
        toolbar.append(spacer)
        self.dismiss = make_button("Dismiss all", lambda: self.run("dismiss", "--all"))
        self.dismiss.set_sensitive(False)
        toolbar.append(self.dismiss)
        content.append(toolbar)

        self.message = make_label("", "error", lines=2)
        self.message.set_visible(False)
        content.append(self.message)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        max_height = min(650, max(100, self.output_height - 165))
        scroll = Gtk.ScrolledWindow(
            hscrollbar_policy=Gtk.PolicyType.NEVER,
            propagate_natural_height=True,
            min_content_height=min(360, max_height),
            max_content_height=max_height,
        )
        scroll.set_child(self.list)
        content.append(scroll)

    def start(self):
        if self.options.fixture:
            self.update(FIXTURES)
        else:
            self.show_message("Loading…")
            self.refresh()
        self.reveal()

    def reveal(self):
        if self.get_visible() or self.closing:
            return

        super().reveal()
        if not self.options.fixture:
            self.refresh_timer = GLib.timeout_add_seconds(2, self.refresh)
        if self.options.seconds:
            self.close_timer = GLib.timeout_add_seconds(self.options.seconds, self.close_after_timeout)

    def close_after_timeout(self):
        self.close_timer = 0
        self.close()
        return GLib.SOURCE_REMOVE

    def on_close(self, *_):
        super().on_close(*_)
        if self.refresh_timer:
            GLib.source_remove(self.refresh_timer)
        if self.close_timer:
            GLib.source_remove(self.close_timer)
        self.executor.shutdown(wait=False, cancel_futures=True)
        return False

    def set_grouped(self, button, grouped):
        if button.get_active() and grouped != self.grouped:
            self.grouped = grouped
            self.render()

    def set_dnd(self, _switch, _value):
        self.run("mode", "-t", "do-not-disturb")
        return True

    def refresh(self):
        self.submit(None)
        return GLib.SOURCE_CONTINUE

    def open_notice(self, notice, app):
        if self.options.fixture:
            self.show_message(f"Sample action: open {notice.sender}")
        elif any(key == "default" for key, _ in notice.actions):
            self.submit(("invoke", "-n", str(notice.id), "--", "default"), close_on_success=True)
        elif app:
            try:
                context = self.get_display().get_app_launch_context()
                if app.launch([], context):
                    self.close()
                else:
                    self.show_message(f"Could not open {notice.sender}.")
            except GLib.Error:
                self.show_message(f"Could not open {notice.sender}.")

    def run(self, *args):
        if self.options.fixture:
            if args[0] == "mode":
                self.update(mako.Snapshot(self.snapshot.notices, not self.snapshot.dnd))
            elif args[0] == "dismiss":
                remaining = tuple(item for item in self.snapshot.notices
                                  if not (args[-1] == "--all" or str(item.id) == args[-1]))
                self.update(mako.Snapshot(remaining, self.snapshot.dnd))
            elif args[0] == "invoke":
                self.show_message(f"Sample action: {args[-1].capitalize()}")
            return
        self.submit(args)

    def submit(self, args, close_on_success=False):
        if self.job is not None:
            if args is not None:
                self.show_message("Notification history is updating. Try the action again.")
            return

        def read():
            if args and args[0] == "dismiss":
                snapshot = self.snapshot
                choices = tuple(notice for notice in snapshot.notices
                                if args[-1] == "--all" or str(notice.id) == args[-1])
                current = mako.snapshot()
                if current.owner == snapshot.owner:
                    active = {notice.id for notice in current.notices if notice.active}
                    for notice in choices:
                        if notice.id in active:
                            try:
                                mako.control("dismiss", "--no-history", "-n", str(notice.id))
                            except subprocess.CalledProcessError:
                                if any(item.id == notice.id and item.active
                                       for item in mako.snapshot().notices):
                                    raise
                    record_dismissal(current, {notice.id for notice in choices})
            elif args:
                mako.control(*args)
            return None if close_on_success else mako.snapshot()

        self.job = self.executor.submit(read)
        self.job.add_done_callback(lambda future: GLib.idle_add(self.finish, future))

    def finish(self, future):
        self.job = None
        if self.closing:
            return GLib.SOURCE_REMOVE
        try:
            snapshot = future.result()
            if snapshot is None:
                self.close()
                return GLib.SOURCE_REMOVE
            self.update(snapshot)
            self.show_message("")
            self.fit_content_height()
        except (GLib.Error, subprocess.SubprocessError, ValueError, KeyError, OSError):
            self.show_message("Could not read or update Mako notifications.")
        return GLib.SOURCE_REMOVE

    def show_message(self, message):
        self.message.set_text(message)
        self.message.set_visible(bool(message))

    def update(self, snapshot):
        if not self.options.fixture:
            snapshot = replace(snapshot, notices=pending(snapshot))
        if self.snapshot == snapshot:
            return
        self.snapshot = snapshot
        if self.dnd.get_active() != snapshot.dnd:
            self.dnd.handler_block_by_func(self.set_dnd)
            self.dnd.set_state(snapshot.dnd)
            self.dnd.set_active(snapshot.dnd)
            self.dnd.handler_unblock_by_func(self.set_dnd)
        self.dismiss.set_sensitive(bool(snapshot.notices))
        self.render()

    def render(self):
        while child := self.list.get_first_child():
            self.list.remove(child)
        if self.snapshot is None:
            return
        notices = self.snapshot.notices
        if not notices:
            self.list.append(make_label("No notifications", "empty"))
            return
        if self.grouped:
            senders = dict.fromkeys(notice.sender for notice in notices)
            for sender in senders:
                entries = [notice for notice in notices if notice.sender == sender]
                group = self.group_header(sender, len(entries))
                self.list.append(group)
                if sender not in self.collapsed:
                    for notice in entries:
                        self.list.append(self.card(notice, show_sender=False))
        else:
            for active, entries in groupby(notices, key=lambda notice: notice.active):
                self.list.append(make_label("Active" if active else "Recent", "sender"))
                for notice in entries:
                    self.list.append(self.card(notice, show_sender=True))

    def group_header(self, sender, count):
        collapsed = sender in self.collapsed
        icon = Gtk.Image.new_from_icon_name(
            "pan-end-symbolic" if collapsed else "pan-down-symbolic")
        icon.set_pixel_size(13)
        row = Gtk.Box(spacing=6)
        name = make_label(sender, "group-name")
        name.set_hexpand(True)
        row.append(icon)
        row.append(name)
        row.append(make_label(str(count), "count"))
        button = Gtk.Button(child=row)
        button.add_css_class("group")

        def toggle(_button):
            if sender in self.collapsed:
                self.collapsed.remove(sender)
            else:
                self.collapsed.add(sender)
            self.render()

        button.connect("clicked", toggle)
        return button

    def card(self, notice, show_sender):
        row = Gtk.Box(spacing=10)
        row.add_css_class("notice")
        if notice.urgency == 2:
            row.add_css_class("critical")
        elif "capture" in notice.sender.lower():
            row.add_css_class("capture")
        sender = notice.desktop_entry, notice.sender
        if sender not in self.sender_apps:
            self.sender_apps[sender] = desktop_app_for(notice)
        app = self.sender_apps[sender]
        main = Gtk.Box(spacing=10, hexpand=True)
        main.append(icon_for(notice, app, self.get_display()))

        text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True)
        if show_sender:
            text.append(make_label(notice.sender, "sender"))
        text.append(make_label(notice.summary or notice.sender, "summary", lines=2))
        if notice.body:
            text.append(make_label(notice.body, "body", lines=3))
        main.append(text)

        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5, hexpand=True)
        can_open = self.options.fixture or app or any(key == "default" for key, _ in notice.actions)
        if can_open:
            primary = Gtk.Button(child=main)
            primary.add_css_class("notice-open")
            primary.set_tooltip_text(f"Open {notice.sender}")
            primary.connect("clicked", lambda _: self.open_notice(notice, app))
            details.append(primary)
        else:
            details.append(main)

        extra_actions = [(key, label) for key, label in notice.actions if key != "default"]
        if extra_actions:
            actions = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, column_spacing=6,
                                  row_spacing=3, margin_start=42, activate_on_single_click=False)
            for key, label in extra_actions:
                command = ("invoke", "-n", str(notice.id), "--", key)
                actions.append(make_button(label or "Open", lambda args=command: self.run(*args), "action"))
            details.append(actions)
        row.append(details)
        dismiss = Gtk.Button(icon_name="window-close-symbolic", valign=Gtk.Align.START)
        dismiss.set_tooltip_text("Dismiss notification")
        dismiss.connect("clicked", lambda _: self.run("dismiss", "-n", str(notice.id)))
        row.append(dismiss)
        return row


class Preview(Gtk.Application):
    def __init__(self, options):
        if options.prewarm:
            super().__init__(application_id="local.desktop.NotificationHistory", flags=Gio.ApplicationFlags.IS_SERVICE)
        elif options.toggle:
            super().__init__(application_id="local.desktop.NotificationHistory")
        else:
            super().__init__(application_id="local.desktop.NotificationPreview",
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
            self.open_panel()
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as error:
            self.startup_error = True
            print(f"Notification history: {error}", file=sys.stderr)
            self.quit()

    def open_panel(self):
        display = Gdk.Display.get_default()
        if not Layer.is_supported():
            raise RuntimeError("The compositor does not support GTK 4 Layer Shell")
        if not self.style_loaded:
            load_style(display, self.options.palette, "notification.css")
            self.style_loaded = True
        window = HistoryPanel(self, self.options)
        window.start()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prewarm", action="store_true", help="initialize without opening a window")
    parser.add_argument("--toggle", action="store_true", help="toggle the Waybar history panel")
    parser.add_argument("--fixture", action="store_true", help="use sample notifications")
    parser.add_argument("--inherit-notification-layer", action="store_true",
                        help="use the desktop’s existing notification blur rule during visual review")
    parser.add_argument("--output", help="Hyprland output name")
    parser.add_argument("--anchor-x", type=int, help="horizontal anchor in output-local logical pixels")
    parser.add_argument("--seconds", type=int, default=0, help="automatically close after this many seconds")
    cfg = Path(os.environ.get("XDG_CONFIG_HOME", "~/.config")).expanduser()
    parser.add_argument("--palette", type=Path, default=cfg / "waybar" / "github-dark.css")
    options = parser.parse_args()
    if options.prewarm and (options.fixture or options.output or options.anchor_x is not None or options.seconds):
        parser.error("--prewarm requires live, untimed session mode")
    options.toggle = options.toggle or options.prewarm
    app = Preview(options)
    result = app.run([])
    return 1 if app.startup_error else result


if __name__ == "__main__":
    raise SystemExit(main())
