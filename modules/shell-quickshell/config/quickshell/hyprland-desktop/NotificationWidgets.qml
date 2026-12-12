import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland

Scope {
    id: widgets

    property NotificationPreview state
    property ShellScreen selectedScreen
    readonly property bool panelVisible: historyPopup.backingWindowVisible
    readonly property ShellScreen focusedScreen: Quickshell.screens.find(
        screen => Hyprland.monitorFor(screen) === Hyprland.focusedMonitor)
        ?? Quickshell.screens[0] ?? null

    function open(output: string): void {
        const screen = output
            ? Quickshell.screens.find(screen => screen.name === output)
            : focusedScreen;
        if (state && screen)
            selectedScreen = screen;
    }

    function close(): void {
        selectedScreen = null;
    }

    function toggle(output: string): void {
        if (selectedScreen)
            close();
        else
            open(output);
    }

    Connections {
        target: Quickshell
        function onScreensChanged() {
            if (widgets.selectedScreen && !Quickshell.screens.includes(widgets.selectedScreen))
                widgets.close();
        }
    }

    NotificationToasts {
        state: widgets.state
        screen: widgets.focusedScreen
        suppressed: !!widgets.selectedScreen
    }

    // The native popup needs a Wayland parent. This invisible 1 px anchor has
    // an empty input region and exists only while the widget is requested.
    PanelWindow {
        id: anchorWindow

        visible: !!widgets.selectedScreen
        screen: widgets.selectedScreen
        anchors { top: true; right: true }
        margins { top: 4; right: 16 }
        implicitWidth: 1
        implicitHeight: 1
        exclusionMode: ExclusionMode.Normal
        exclusiveZone: 0
        color: "transparent"
        mask: Region {}
        WlrLayershell.namespace: "hyprland-desktop-notification-anchor"
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

        Item {
            id: popupAnchor
            anchors.fill: parent
        }

        NotificationPopup {
            id: historyPopup
            anchorItem: popupAnchor
            state: widgets.state
            visible: anchorWindow.backingWindowVisible && !!widgets.selectedScreen
            onDismissed: widgets.close()
        }
    }
}
