import QtQuick
import Quickshell
import Quickshell.Io

ShellRoot {
    // The preview launcher sets this flag after creating its private bus.
    readonly property bool isolated: Quickshell.env("QS_PREVIEW_NOTIFICATIONS") === "1"
        && /^unix:path=\/tmp\/dbus-/.test(Quickshell.env("DBUS_SESSION_BUS_ADDRESS"))
    readonly property bool liveNotifications: Quickshell.env("QS_DESKTOP_NOTIFICATIONS") === "1"
    readonly property bool showWidgets: (isolated || liveNotifications && !showBar) && Quickshell.env("QT_QPA_PLATFORM") !== "offscreen"
    readonly property bool showBar: (Quickshell.env("QS_PREVIEW_BAR") === "1"
        || Quickshell.env("QS_DESKTOP_BAR") === "1")
        && Quickshell.env("QT_QPA_PLATFORM") !== "offscreen"

    LazyLoader {
        id: notifications
        active: isolated || liveNotifications
        component: NotificationPreview {}
    }

    LazyLoader {
        id: widgets
        source: showWidgets ? "NotificationWidgets.qml" : ""
        active: showWidgets
        onItemChanged: {
            if (item)
                item.state = Qt.binding(() => notifications.item);
        }
    }

    LazyLoader {
        id: desktop
        source: showBar ? "PreviewDesktop.qml" : ""
        active: showBar
        onItemChanged: {
            if (item && liveNotifications)
                item.notifications = Qt.binding(() => notifications.item);
        }
    }

    IpcHandler {
        target: "notifications"

        function openOn(output: string): void {
            const panel = desktop.item?.panelForOutput(output);
            if (panel && notifications.item) {
                close();
                panel.openPopup = "notifications";
            } else {
                widgets.item?.open(output);
            }
        }

        function open(): void { openOn(""); }

        function close(): void {
            const panel = desktop.item?.panelWithPopup("notifications");
            if (panel)
                panel.openPopup = "";
            widgets.item?.close();
        }

        function toggle(): void {
            if (desktop.item && notifications.item) {
                if (desktop.item.panelWithPopup("notifications"))
                    close();
                else
                    open();
            } else {
                widgets.item?.toggle("");
            }
        }

        function toggleDnd(): void {
            if (notifications.item)
                notifications.item.dnd = !notifications.item.dnd;
        }

        function status(): string {
            const state = notifications.item;
            const panel = desktop.item?.panelWithPopup("notifications");
            return JSON.stringify({
                enabled: !!state,
                output: panel?.screen?.name ?? widgets.item?.selectedScreen?.name ?? "",
                open: !!panel || (widgets.item?.panelVisible ?? false),
                dnd: state?.dnd ?? false,
                unread: state?.unread ?? 0,
                count: state?.history.length ?? 0
            });
        }
    }

    IpcHandler {
        target: "calendar"

        function openOn(output: string): void {
            const panel = desktop.item?.panelForOutput(output);
            if (panel) {
                close();
                panel.openPopup = "calendar";
            }
        }

        function open(): void { openOn(""); }

        function close(): void {
            const panel = desktop.item?.panelWithPopup("calendar");
            if (panel)
                panel.openPopup = "";
        }

        function toggle(): void {
            if (desktop.item?.panelWithPopup("calendar"))
                close();
            else
                open();
        }

        function status(): string {
            const panel = desktop.item?.panelWithPopup("calendar");
            return JSON.stringify({
                output: panel?.screen?.name ?? "",
                visible: panel?.calendarVisible ?? false,
                weeks: panel?.calendarWeeks ?? 0
            });
        }
    }

    IpcHandler {
        target: "widgets"

        function openOn(name: string, output: string): void {
            if (name === "display") {
                desktop.item?.startDisplay(output);
                return;
            }
            const panel = desktop.item?.panelForOutput(output);
            if (panel?.statusWidgets[name]) {
                close(name);
                panel.showPopup(name);
            }
        }

        function toggle(name: string): void {
            if (desktop.item?.panelWithPopup(name))
                close(name);
            else
                openOn(name, "");
        }

        function close(name: string): void {
            if (name === "display") {
                desktop.item?.cancelDisplay();
                return;
            }
            const panel = desktop.item?.panelWithPopup(name);
            if (panel?.statusWidgets[name])
                panel.openPopup = "";
        }

        function status(name: string): string {
            const panel = desktop.item?.panelWithPopup(name);
            return JSON.stringify({
                output: panel?.screen?.name ?? "",
                visible: panel?.statusWidgets[name]?.backingWindowVisible ?? false
            });
        }
    }
    IpcHandler {
        target: "switcher"

        function cycle(step: int): void {
            const panel = desktop.item?.panelWithPopup("switcher") ?? desktop.item?.panelForOutput("");
            if (panel) {
                panel.openPopup = "switcher";
                panel.statusWidgets.switcher.cycle(step < 0 ? -1 : 1);
            }
        }

        function status(): string {
            const panel = desktop.item?.panelWithPopup("switcher");
            const picker = panel?.statusWidgets.switcher;
            return JSON.stringify({
                cycling: picker?.cycling ?? false,
                address: picker?.selectedAddress ?? ""
            });
        }

        function commit(): void {
            desktop.item?.panelWithPopup("switcher")?.statusWidgets.switcher.commit();
        }
    }
    IpcHandler {
        target: "media"

        function toggle(): void {
            const panel = desktop.item?.panelWithPopup("spotify") ?? desktop.item?.panelForOutput("");
            panel?.togglePopup("spotify");
        }

        function preset(name: string): void {
            const panel = desktop.item?.panelWithPopup("spotify") ?? desktop.item?.panelForOutput("");
            panel?.statusWidgets.spotify.setPreset(name);
        }

        function status(): string {
            const panel = desktop.item?.panelWithPopup("spotify") ?? desktop.item?.panelForOutput("");
            const widget = panel?.statusWidgets.spotify;
            return JSON.stringify({
                available: !!widget?.player,
                preset: widget?.presets[widget.presetIndex] ?? "",
                artwork: !!widget?.artwork.art,
                outputs: widget?.routes.outputs.length ?? 0
            });
        }
    }

    IpcHandler {
        target: "caffeine"

        function set(seconds: int): void {
            if ([-1, 0, 900, 1800, 3600].includes(seconds))
                desktop.item?.status.setCaffeine(seconds);
        }

        function status(): string {
            const state = desktop.item?.status;
            return JSON.stringify({
                duration: state?.caffeineDuration ?? 0,
                error: state?.caffeineError ?? ""
            });
        }
    }
}
