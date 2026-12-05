"""Actions for the window shown in Waybar's focused title."""

import subprocess

from popup import Gtk
from status_common import StatusPanel, button, label
from windows import read, valid_client


class WindowMenu(StatusPanel):
    def __init__(self, app, options):
        super().__init__(app, options, "Window", 284)
        self.get_child().add_css_class("window-menu")
        self.window = (
            {"address": "0x1", "mapped": True, "title": "Sample window", "floating": False,
             "fullscreen": 0, "workspace": {"id": 2}}
            if options.fixture else read("activewindow")
        )
        if not valid_client(self.window):
            self.message("No focused window.")
            return

        self.body.append(label(self.window.get("title") or "Focused window", "widget-muted"))
        self.pages = Gtk.Stack()
        self.body.append(self.pages)
        actions = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.pages.add_named(actions, "actions")

        self.add_action(actions, "Hide", "view-hidden-symbolic", lambda: self.move("special:hidden"))
        float_label = "Tile window" if self.window["floating"] else "Float window"
        self.add_action(actions, float_label, "window-restore-symbolic",
                        lambda: self.run("togglefloating", self.target))
        fullscreen_label = "Exit fullscreen" if self.window["fullscreen"] & 2 else "Fullscreen"
        self.add_action(actions, fullscreen_label, "view-fullscreen-symbolic", self.fullscreen)
        self.add_action(actions, "Move to Workspace", "go-next-symbolic",
                        lambda: self.pages.set_visible_child_name("workspaces"))

        workspaces = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.pages.add_named(workspaces, "workspaces")
        self.add_action(workspaces, "Back", "go-previous-symbolic",
                        lambda: self.pages.set_visible_child_name("actions"))
        grid = Gtk.Grid(column_homogeneous=True, column_spacing=6, row_spacing=6)
        workspaces.append(grid)
        for index in range(9):
            number = index + 1
            item = button(str(number), lambda number=number: self.move(str(number)))
            item.set_sensitive(number != self.window["workspace"]["id"])
            grid.attach(item, index % 3, index // 3, 1, 1)

    @property
    def target(self):
        return f"address:{self.window['address']}"

    @staticmethod
    def add_action(parent, text, icon, callback):
        item = button("", callback)
        row = Gtk.Box(spacing=8)
        row.append(Gtk.Image(icon_name=icon))
        row.append(label(text, expand=True))
        item.set_child(row)
        parent.append(item)

    def move(self, workspace):
        self.run("movetoworkspacesilent", f"{workspace},{self.target}")

    def fullscreen(self):
        self.run("fullscreen", "0", focus=True)

    def run(self, action, argument, *, focus=False):
        if self.options.fixture:
            self.close()
            return
        try:
            if not any(valid_client(client) and client["address"] == self.window["address"]
                       and client["pid"] == self.window["pid"] for client in read("clients")):
                self.message("This window has closed.")
                return
            if focus:
                self.dispatch("focuswindow", self.target)
                if read("activewindow").get("address") != self.window["address"]:
                    self.message("Could not focus this window.")
                    return
            self.dispatch(action, argument)
        except (OSError, ValueError, subprocess.SubprocessError):
            self.message("Could not update this window.")
            return
        self.close()

    @staticmethod
    def dispatch(action, argument):
        reply = subprocess.check_output(
            ("hyprctl", "dispatch", action, argument), text=True, timeout=1,
        )
        if reply.strip() != "ok":
            raise ValueError(reply.strip())
