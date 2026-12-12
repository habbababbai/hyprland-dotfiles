import QtQuick
import Quickshell
import Quickshell.Wayland

PanelWindow {
    id: panel

    required property NotificationPreview state
    property bool suppressed: false

    anchors { top: true; right: true }
    margins { top: 50; right: 16 }
    implicitWidth: 360
    implicitHeight: Math.max(1, cards.implicitHeight)
    exclusionMode: ExclusionMode.Normal
    exclusiveZone: 0
    color: "transparent"
    visible: !suppressed && (state?.toasts.length ?? 0) > 0
    WlrLayershell.namespace: "hyprland-desktop-notification-toast"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

    Column {
        id: cards
        width: parent.width
        spacing: 8

        Repeater {
            model: panel.state?.toasts.slice(0, 3) ?? []
            NotificationCard {
                required property var modelData
                entry: modelData
                width: cards.width
                toast: true
                onDismissRequested: panel.state.hideToast(notice.id)
            }
        }
    }
}
