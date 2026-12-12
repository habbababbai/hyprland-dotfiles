import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Hyprland

CenteredWidget {
    id: popup

    required property BarStatus status
    property string mode: "Screenshot"
    property bool displayPicker: false
    readonly property bool recording: status.capture.class === "recording"

    title: displayPicker ? qsTr("Choose a display") : qsTr("Capture")
    implicitWidth: Math.min(570, (screen?.width ?? 594) - 24)

    onVisibleChanged: {
        if (visible) {
            mode = "Screenshot";
            displayPicker = false;
        }
    }

    function run(action, output) {
        const command = ["python3", "-B", status.widgets + "capture_widget_action.py", action];
        if (output)
            command.push("--display", output);
        dismissed();
        Quickshell.execDetached({command});
    }

    RowLayout {
        Layout.fillWidth: true
        visible: popup.recording

        BarGlyph { text: ""; color: Theme.red }
        Text {
            Layout.fillWidth: true
            text: qsTr("Recording in progress")
            color: Theme.text
            font.family: Theme.fontFamily
        }
        WidgetButton {
            text: qsTr("Stop recording")
            onClicked: popup.run("Stop recording")
        }
    }

    RowLayout {
        Layout.fillWidth: true
        visible: !popup.recording && !popup.displayPicker
        Repeater {
            model: ["Screenshot", "Record"]
            WidgetButton {
                required property string modelData
                Layout.fillWidth: true
                text: modelData === "Screenshot" ? "  " + qsTr("Screenshot") : "  " + qsTr("Record")
                checked: modelData === popup.mode
                onClicked: popup.mode = modelData
            }
        }
    }

    RowLayout {
        Layout.fillWidth: true
        visible: !popup.recording && !popup.displayPicker
        spacing: 10

        Repeater {
            model: [
                { scope: "Display", title: qsTr("Display"), glyph: "󰍹", detail: qsTr("An entire monitor") },
                { scope: "Window", title: qsTr("Window"), glyph: "󰖯", detail: qsTr("One application window") },
                { scope: "Selection", title: qsTr("Selection"), glyph: "󰩭", detail: qsTr("An area you draw") }
            ]
            WidgetButton {
                id: card
                required property var modelData
                Layout.fillWidth: true
                implicitHeight: 103
                Accessible.name: modelData.title

                background: Rectangle {
                    radius: 9
                    color: Qt.alpha(card.hovered || card.visualFocus ? Theme.blue : Theme.text, 0.075)
                    border.color: Qt.alpha(card.hovered || card.visualFocus ? Theme.blue : Theme.text, 0.25)
                }

                contentItem: ColumnLayout {
                    spacing: 5
                    BarGlyph {
                        Layout.alignment: Qt.AlignHCenter
                        text: card.modelData.glyph
                        color: Theme.blue
                        font.pixelSize: 26
                    }
                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: card.modelData.title
                        color: Theme.text
                        font.family: Theme.fontFamily
                        font.bold: true
                    }
                    Text {
                        Layout.fillWidth: true
                        text: card.modelData.detail
                        color: Theme.muted
                        font.family: Theme.fontFamily
                        font.pixelSize: 12
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                    }
                }

                onClicked: {
                    if (modelData.scope === "Display" && Hyprland.monitors.values.length > 1)
                        popup.displayPicker = true;
                    else
                        popup.run(popup.mode + " · " + modelData.scope,
                                  modelData.scope === "Display" ? popup.screen?.name : "");
                }
            }
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        visible: !popup.recording && popup.displayPicker

        Repeater {
            model: Hyprland.monitors.values
            WidgetButton {
                required property var modelData
                Layout.fillWidth: true
                leading: true
                text: "󰍹  " + modelData.name + "  " + modelData.description
                onClicked: popup.run(popup.mode + " · Display", modelData.name)
            }
        }
        WidgetButton {
            Layout.fillWidth: true
            text: qsTr("Back")
            onClicked: popup.displayPicker = false
        }
    }
}
