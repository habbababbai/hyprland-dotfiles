import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

WidgetPopup {
    id: popup

    required property BarStatus status
    property bool radioEnabled: false
    property bool radioKnown: false
    property string errorMessage: ""

    title: qsTr("Wi-Fi")
    implicitWidth: 304

    headerAction: Switch {
        font.family: Theme.fontFamily
        checked: popup.radioEnabled
        enabled: popup.radioKnown && !setRadio.running
        Accessible.name: qsTr("Wi-Fi radio")
        onClicked: {
            setRadio.command = ["nmcli", "radio", "wifi", checked ? "on" : "off"];
            setRadio.running = true;
        }
    }

    onVisibleChanged: {
        if (visible) {
            errorMessage = "";
            readRadio.running = true;
        }
    }
    Process {
        id: readRadio
        environment: ({LC_ALL: "C"})
        command: ["nmcli", "-t", "-f", "WIFI", "radio"]
        stdout: StdioCollector {
            onStreamFinished: {
                const state = text.trim();
                popup.radioKnown = state === "enabled" || state === "disabled";
                popup.radioEnabled = state === "enabled";
            }
        }
    }
    Process {
        id: setRadio
        onExited: (exitCode) => {
            popup.errorMessage = exitCode === 0 ? "" : qsTr("Could not change Wi-Fi radio state.");
            readRadio.running = true;
        }
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 72
        color: Qt.alpha(Theme.text, 0.055)
        radius: 8

        RowLayout {
            anchors.fill: parent
            anchors.margins: 11
            spacing: 11

            BarGlyph {
                text: popup.status.wifi && popup.radioEnabled ? "" : "󰖪"
                color: Theme.blue
                font.pixelSize: 24
            }
            ColumnLayout {
                spacing: 3

                Text {
                    Layout.fillWidth: true
                    text: !popup.radioKnown ? qsTr("Checking Wi-Fi…")
                        : !popup.radioEnabled ? qsTr("Wi-Fi is off")
                        : popup.status.wifi.replace(/ · \d+%$/, "") || qsTr("Not connected")
                    color: Theme.text
                    font.family: Theme.fontFamily
                    font.pixelSize: 13
                    font.bold: true
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                }
                Text {
                    Layout.fillWidth: true
                    text: popup.radioEnabled && popup.status.wifi
                        ? qsTr("Connected · %1 signal").arg(popup.status.wifi.match(/\d+%$/)?.[0] ?? "")
                        : popup.radioEnabled ? qsTr("Choose a network in Wi-Fi Settings")
                        : qsTr("Turn on Wi-Fi to connect")
                    color: Theme.muted
                    font.family: Theme.fontFamily
                    font.pixelSize: 12
                    elide: Text.ElideRight
                    textFormat: Text.PlainText
                }
            }
        }
    }

    Text {
        font.family: Theme.fontFamily
        visible: text.length > 0
        text: popup.errorMessage
        color: Theme.red
    }
    WidgetButton {
        Layout.fillWidth: true
        text: qsTr("Wi-Fi Settings")
        onClicked: {
            popup.dismissed();
            Quickshell.execDetached({
                command: ["gnome-control-center", "wifi"],
                environment: {XDG_CURRENT_DESKTOP: "GNOME"}
            });
        }
    }
}
