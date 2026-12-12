import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Hyprland

WidgetPopup {
    id: popup

    required property HyprlandToplevel focusedWindow
    property HyprlandToplevel targetWindow: null
    property bool chooseWorkspace: false
    readonly property string target: targetWindow?.address ? "address:0x" + targetWindow.address : ""

    title: qsTr("Window")
    implicitWidth: 284

    onVisibleChanged: {
        if (visible) {
            targetWindow = focusedWindow;
            chooseWorkspace = false;
        } else {
            targetWindow = null;
        }
    }

    function dispatch(action, argument) {
        if (!target || !Hyprland.toplevels.values.includes(targetWindow))
            return;
        popup.dismissed();
        Hyprland.dispatch(action + " " + argument);
    }

    Text {
        Layout.fillWidth: true
        text: popup.targetWindow?.title || qsTr("No focused window.")
        elide: Text.ElideRight
        color: Theme.muted
        font.pixelSize: 12
        font.family: Theme.fontFamily
        textFormat: Text.PlainText
    }

    ColumnLayout {
        Layout.fillWidth: true
        visible: !!popup.target && !popup.chooseWorkspace
        spacing: 6

        WidgetButton {
            Layout.fillWidth: true
            leading: true
            text: "󰈉  " + qsTr("Hide")
            onClicked: popup.dispatch("movetoworkspacesilent", "special:hidden," + popup.target)
        }
        WidgetButton {
            Layout.fillWidth: true
            leading: true
            text: "󰖯  " + (popup.targetWindow?.lastIpcObject.floating ? qsTr("Tile window") : qsTr("Float window"))
            onClicked: popup.dispatch("togglefloating", popup.target)
        }
        WidgetButton {
            Layout.fillWidth: true
            leading: true
            text: "󰊓  " + ((popup.targetWindow?.lastIpcObject.fullscreen ?? 0) & 2
                ? qsTr("Exit fullscreen") : qsTr("Fullscreen"))
            onClicked: {
                const address = popup.target;
                if (!address || !Hyprland.toplevels.values.includes(popup.targetWindow))
                    return;
                popup.dismissed();
                Quickshell.execDetached({command: ["sh", "-c",
                    'test "$(hyprctl dispatch focuswindow "$1")" = ok && test "$(hyprctl -j activewindow | jq -r .address)" = "${1#address:}" && exec hyprctl dispatch fullscreen 0',
                    "window-fullscreen", address]});
            }
        }
        WidgetButton {
            Layout.fillWidth: true
            leading: true
            text: "›  " + qsTr("Move to Workspace")
            onClicked: popup.chooseWorkspace = true
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        visible: !!popup.target && popup.chooseWorkspace
        spacing: 6

        WidgetButton {
            Layout.fillWidth: true
            leading: true
            text: "‹  " + qsTr("Back")
            onClicked: popup.chooseWorkspace = false
        }

        GridLayout {
            Layout.fillWidth: true
            columns: 3

            Repeater {
                model: 9

                WidgetButton {
                    required property int index
                    Layout.fillWidth: true
                    text: String(index + 1)
                    enabled: popup.targetWindow?.workspace?.id !== index + 1
                    onClicked: popup.dispatch("movetoworkspacesilent", text + "," + popup.target)
                }
            }
        }
    }
}
