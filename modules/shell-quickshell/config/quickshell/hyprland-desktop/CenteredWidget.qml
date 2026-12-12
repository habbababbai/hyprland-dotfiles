import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland

PanelWindow {
    id: popup

    required property string title
    property Item initialFocus: frame
    property alias headerAction: frame.headerAction
    property alias headerIcon: frame.headerIcon
    default property alias body: frame.body
    signal dismissed()

    visible: false
    color: "transparent"
    implicitHeight: frame.implicitHeight
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "hd-widget"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.OnDemand

    onBackingWindowVisibleChanged: {
        if (backingWindowVisible) {
            Qt.callLater(() => {
                if (popup.backingWindowVisible) {
                    focusGrab.active = true;
                    popup.initialFocus?.forceActiveFocus();
                }
            });
        } else {
            focusGrab.active = false;
        }
    }

    data: [
        HyprlandFocusGrab {
            id: focusGrab
            windows: [popup]
            onCleared: if (popup.visible) popup.dismissed()
        },
        WidgetFrame {
            id: frame
            anchors.fill: parent
            title: popup.title
            onDismissed: popup.dismissed()
        }
    ]
}
