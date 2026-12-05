"""Read StatusNotifier items and dispatch tray actions over the session bus."""

from dataclasses import dataclass

from gi.repository import Gio, GLib

WATCHER = "org.kde.StatusNotifierWatcher"
ITEM = "org.kde.StatusNotifierItem"
PROPERTIES = "org.freedesktop.DBus.Properties"
MENU = "com.canonical.dbusmenu"


@dataclass(frozen=True)
class Item:
    service: str
    path: str
    title: str
    icon: str = ""
    theme_path: str = ""
    pixmap: tuple = ()
    menu: str = ""
    menu_only: bool = False
    app_id: str = ""

    @property
    def network_manager(self):
        return self.app_id == "nm-applet"


def call(service, path, interface, method, parameters=None):
    connection = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    return connection.call_sync(service, path, interface, method, parameters, None,
                                Gio.DBusCallFlags.NO_AUTO_START, 800, None).unpack()


def registered():
    return call(WATCHER, "/StatusNotifierWatcher", PROPERTIES, "Get",
                GLib.Variant("(ss)", (WATCHER, "RegisteredStatusNotifierItems")))[0]


def items():
    result = []
    for address in registered():
        service, slash, path = address.partition("/")
        try:
            path = "/" + path if slash else "/StatusNotifierItem"
            values, = call(service, path, PROPERTIES, "GetAll", GLib.Variant("(s)", (ITEM,)))
        except GLib.Error:
            continue
        icon = values.get("IconName", "")
        pixmap = values.get("IconPixmap", ())
        if values.get("Status") == "NeedsAttention":
            icon = values.get("AttentionIconName") or icon
            pixmap = values.get("AttentionIconPixmap") or pixmap
        variants = [image for image in pixmap if 0 < image[0] <= 256 and 0 < image[1] <= 256]
        selected = min(variants, key=lambda image: abs(max(image[0], image[1]) - 24)) if variants else ()
        result.append(Item(service, path, values.get("Title") or values.get("Id") or service,
                           icon, values.get("IconThemePath", ""), tuple(selected),
                           values.get("Menu", ""), values.get("ItemIsMenu", False), values.get("Id", "")))
    return tuple(result)


def activate(item, name, x, y):
    call(item.service, item.path, ITEM, name, GLib.Variant("(ii)", (x, y)))


def layout(item, entry=0):
    try:
        call(item.service, item.menu, MENU, "AboutToShow", GLib.Variant("(i)", (entry,)))
    except GLib.Error:
        pass
    _, node = call(item.service, item.menu, MENU, "GetLayout",
                   GLib.Variant("(iias)", (entry, 1, [])))
    return node[2]


def click(item, entry):
    call(item.service, item.menu, MENU, "Event",
         GLib.Variant("(isvu)", (entry, "clicked", GLib.Variant("i", 0), 0)))
