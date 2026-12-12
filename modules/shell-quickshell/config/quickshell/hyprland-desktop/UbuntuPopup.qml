import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell
import Quickshell.Hyprland

WidgetPopup {
    id: popup

    property string page: "home"
    property var pending: null
    property HyprlandToplevel killTarget: null
    property string errorMessage: ""

    title: page === "picker" ? qsTr("Force Quit an app") : qsTr("Ubuntu")
    implicitWidth: 296
    headerIcon: "file://" + (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/waybar/icons/ubuntu-white.svg"
    alignLeft: true

    onVisibleChanged: {
        if (visible) {
            page = "home";
            errorMessage = "";
        } else {
            pending = null;
            killTarget = null;
        }
    }

    function run(action) {
        if (action.confirm) {
            pending = action;
            page = "confirm";
        } else {
            execute(action);
        }
    }

    function execute(action) {
        if (action.kill) {
            const target = killTarget;
            if (!target?.address || !Hyprland.toplevels.values.includes(target)) {
                errorMessage = qsTr("The selected window has already closed.");
                page = "picker";
                return;
            }
            popup.dismissed();
            Hyprland.dispatch("killwindow address:0x" + target.address);
        } else {
            popup.dismissed();
            Quickshell.execDetached({
                command: action.command,
                environment: action.settings ? {XDG_CURRENT_DESKTOP: "GNOME"} : {}
            });
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        visible: popup.page === "home"
        spacing: 2

        Repeater {
            model: [
                { text: qsTr("Settings"), icon: "", command: ["gnome-control-center"], settings: true },
                { text: qsTr("Reload Hyprland"), icon: "", command: ["hyprctl", "reload"] },
                { text: qsTr("Force Quit…"), icon: "", picker: true },
                { text: qsTr("Lock"), icon: "", command: ["loginctl", "lock-session"] },
                { text: qsTr("Suspend"), icon: "", command: ["systemctl", "suspend"] },
                { text: qsTr("Log out"), icon: "", command: ["hyprctl", "dispatch", "exit"], confirm: qsTr("Log out of this session?") },
                { text: qsTr("Restart"), icon: "", command: ["systemctl", "reboot"], confirm: qsTr("Restart this computer?") },
                { text: qsTr("Power off"), icon: "", command: ["systemctl", "poweroff"], confirm: qsTr("Power off this computer?"), danger: true }
            ]

            WidgetButton {
                required property var modelData
                Layout.fillWidth: true
                leading: true
                implicitHeight: 34
                ink: modelData.picker || modelData.danger ? Theme.red : Theme.text
                text: modelData.icon + "  " + modelData.text
                onClicked: {
                    if (modelData.picker)
                        popup.page = "picker";
                    else
                        popup.run(modelData);
                }
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        visible: popup.page === "picker"

        WidgetButton {
            Layout.fillWidth: true
            leading: true
            text: "‹  " + qsTr("Back")
            onClicked: {
                popup.errorMessage = "";
                popup.page = "home";
            }
        }

        ListView {
            Layout.fillWidth: true
            Layout.preferredHeight: Math.min(contentHeight, 220)
            clip: true
            model: popup.page === "picker" ? Hyprland.toplevels.values.filter(window => !!window.address) : []
            ScrollBar.vertical: ScrollBar {}

            delegate: WidgetButton {
                required property HyprlandToplevel modelData
                width: ListView.view.width
                leading: true
                text: "󰘔  " + (modelData.title || modelData.wayland?.appId || qsTr("Application"))
                onClicked: {
                    popup.killTarget = modelData;
                    popup.run({
                        kill: true,
                        text: qsTr("Force Quit"),
                        confirm: qsTr("Force quit %1?").arg(modelData.wayland?.appId || modelData.title),
                        detail: qsTr("Unsaved changes may be lost in every window owned by this app process.")
                    });
                }
            }
        }

        Text {
            font.family: Theme.fontFamily
            visible: text.length > 0
            text: popup.errorMessage
            color: Theme.red
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        visible: popup.page === "confirm"

        Text {
            Layout.fillWidth: true
            text: popup.pending?.confirm ?? ""
            wrapMode: Text.Wrap
            color: Theme.text
            font.bold: true
            font.family: Theme.fontFamily
        }
        Text {
            Layout.fillWidth: true
            visible: text.length > 0
            text: popup.pending?.detail ?? ""
            wrapMode: Text.Wrap
            color: Theme.muted
            font.family: Theme.fontFamily
        }
        RowLayout {
            Layout.alignment: Qt.AlignRight
            WidgetButton {
                text: qsTr("Cancel")
                onClicked: popup.page = popup.pending?.kill ? "picker" : "home"
            }
            WidgetButton {
                text: popup.pending?.text ?? ""
                ink: Theme.red
                onClicked: if (popup.pending) popup.execute(popup.pending)
            }
        }
    }
}
