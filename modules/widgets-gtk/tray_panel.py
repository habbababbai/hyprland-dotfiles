"""GTK popup for the registered tray applications."""

import json
import subprocess
from pathlib import Path

from popup import Gdk, GLib, Gtk
from status_common import PollingPanel, button, label
import tray_items as tray


class TrayPanel(PollingPanel):
    def __init__(self, app, options):
        super().__init__(app, options, "Tray", 314)
        self.get_child().add_css_class("tray-panel")
        self.entries = None
        self.open_item = None
        self.menu_stack = []
        self.back = button("go-previous-symbolic", self.go_back, icon=True)
        self.back.set_tooltip_text("Back to tray")
        self.back.set_visible(False)
        self.heading.prepend(self.back)
        self.heading_text = self.heading.get_last_child()
        self.rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.rows.add_css_class("switcher-list")
        max_height = min(600, max(100, self.output_height - 130))
        scroll = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,
                                    propagate_natural_height=True,
                                    min_content_height=min(255, max_height),
                                    max_content_height=max_height)
        scroll.set_child(self.rows)
        self.body.append(scroll)
        try:
            waybar = json.loads(options.palette.with_name("config.jsonc").read_text())
            self.overrides = waybar.get("tray", {}).get("icons", {})
        except (OSError, ValueError):
            self.overrides = {}
        if options.fixture:
            self.update((
                tray.Item("fixture", "/", "Remote Desktop", "computer-symbolic", menu="/Menu"),
                tray.Item("fixture", "/", "Bluetooth", "bluetooth-symbolic", menu="/Menu"),
                tray.Item("fixture", "/", "Spotify", "spotify", menu="/Menu"),
            ))

    def snapshot(self):
        return tuple(entry for entry in tray.items() if not entry.network_manager)

    def clear(self):
        while row := self.rows.get_first_child():
            self.rows.remove(row)

    def app_icon(self, entry):
        theme = Gtk.IconTheme.get_for_display(self.get_display())
        if entry.theme_path and entry.theme_path not in theme.get_search_path():
            theme.add_search_path(entry.theme_path)
        name = self.overrides.get(entry.icon, entry.icon)
        if name.startswith("/") and Path(name).is_file():
            image = Gtk.Image.new_from_file(name)
        elif name and theme.has_icon(name):
            image = Gtk.Image.new_from_icon_name(name)
        elif entry.pixmap:
            width, height, argb = entry.pixmap
            if len(argb) != width * height * 4:
                return Gtk.Image.new_from_icon_name("application-x-executable-symbolic")
            raw = bytes(argb)
            rgba = bytearray(len(raw))
            for byte, source in enumerate((1, 2, 3, 0)):
                rgba[byte::4] = raw[source::4]
            texture = Gdk.MemoryTexture.new(width, height, Gdk.MemoryFormat.R8G8B8A8,
                                            GLib.Bytes.new(bytes(rgba)), width * 4)
            image = Gtk.Image.new_from_paintable(texture)
        else:
            image = Gtk.Image.new_from_icon_name("application-x-executable-symbolic")
        image.set_pixel_size(20)
        return image

    def update(self, snapshot):
        if self.entries == snapshot:
            return
        self.entries = snapshot
        if self.open_item is None:
            self.render_items()

    def render_items(self):
        self.clear()
        self.back.set_visible(False)
        self.heading_text.set_text("Tray")
        self.message("" if self.entries else "No tray apps are registered")
        for entry in self.entries or ():
            row = Gtk.Box(spacing=4)
            primary = Gtk.Button(hexpand=True)
            content = Gtk.Box(spacing=9)
            content.append(self.app_icon(entry))
            content.append(label(entry.title, expand=True))
            primary.set_child(content)
            primary.connect("clicked", lambda _, app=entry: self.interact(app, "Activate"))
            extra = Gtk.GestureClick(button=0)
            extra.connect("released", self.other_click, entry)
            primary.add_controller(extra)
            row.append(primary)
            if entry.menu not in ("", "/", "/NO_DBUSMENU") or entry.menu_only:
                actions = button("view-more-symbolic", lambda app=entry: self.interact(app, "ContextMenu"), icon=True)
                actions.set_tooltip_text(f"{entry.title} menu")
                row.append(actions)
            self.rows.append(row)
        if self.get_visible():
            self.fit_content_height()

    def other_click(self, gesture, _presses, _x, _y, entry):
        mouse = gesture.get_current_button()
        if mouse in (2, 3):
            self.interact(entry, "SecondaryActivate" if mouse == 2 else "ContextMenu")

    def interact(self, entry, action):
        if self.options.fixture:
            self.message(f"Preview action: {entry.title}")
            return
        if action == "ContextMenu" or (action == "Activate" and entry.menu_only):
            if entry.menu not in ("", "/", "/NO_DBUSMENU"):
                self.open_item = entry
                self.menu_stack = []
                if self.show_menu(0):
                    return
                self.open_item = None
            action = "ContextMenu"
        try:
            point = json.loads(subprocess.check_output(("hyprctl", "-j", "cursorpos"), timeout=1))
            self.close()
            tray.activate(entry, action, point["x"], point["y"])
        except (ValueError, KeyError, OSError, subprocess.SubprocessError, GLib.Error) as error:
            print(f"Tray action: {error}", flush=True)

    def show_menu(self, parent):
        try:
            children = tray.layout(self.open_item, parent)
        except GLib.Error:
            return False
        self.menu_stack.append(parent)
        self.clear()
        self.heading_text.set_text(self.open_item.title)
        self.back.set_visible(True)
        self.message("")
        for identifier, properties, descendants in children:
            if not properties.get("visible", True):
                continue
            if properties.get("type") == "separator":
                self.rows.append(Gtk.Separator())
                continue
            title = properties.get("label", "").replace("_", "")
            if not title:
                continue
            if properties.get("toggle-state") == 1:
                title = "✓  " + title
            elif properties.get("toggle-type"):
                title = "○  " + title
            submenu = properties.get("children-display") == "submenu" or bool(descendants)
            if submenu:
                title += "  ›"
            item = button(title, lambda i=identifier, nested=submenu: self.menu_choice(i, nested))
            item.set_sensitive(properties.get("enabled", True))
            self.rows.append(item)
        self.fit_content_height()
        return True

    def menu_choice(self, entry, submenu):
        if submenu:
            if not self.show_menu(entry):
                self.message("Could not open this submenu")
            return
        try:
            tray.click(self.open_item, entry)
        except GLib.Error:
            self.message("Could not run this tray action")
        else:
            self.close()

    def go_back(self):
        if len(self.menu_stack) > 1:
            self.menu_stack.pop()
            parent = self.menu_stack.pop()
            if self.show_menu(parent):
                return
        self.open_item = None
        self.menu_stack = []
        self.render_items()
