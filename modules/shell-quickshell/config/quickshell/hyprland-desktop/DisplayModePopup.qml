import QtQuick
import QtQuick.Layouts

CenteredWidget {
    id: popup
    required property BarStatus status

    readonly property var prompt: status.displayPrompt
    readonly property bool confirming: !!prompt && prompt.deadline !== null

    title: confirming ? qsTr("Keep this display mode?") : qsTr("Display mode")
    implicitWidth: Math.min(418, (screen?.width ?? 442) - 24)

    readonly property var choices: ({
        "Extend": ["󰍹", qsTr("Use both displays as one desktop")],
        "Internal only": ["󰌢", qsTr("Use the laptop display")],
        "External only": ["󰍹", qsTr("Use the external display")],
        "Duplicate": ["", qsTr("Show the same desktop on both displays")]
    })

    ColumnLayout {
        Layout.fillWidth: true
        visible: !popup.confirming

        Repeater {
            model: popup.confirming ? [] : popup.prompt?.choices ?? []

            WidgetButton {
                id: choice
                required property string modelData
                Layout.fillWidth: true
                implicitHeight: 44
                onClicked: popup.status.answerDisplay(modelData)

                contentItem: RowLayout {
                    spacing: 10

                    BarGlyph {
                        text: popup.choices[choice.modelData]?.[0] ?? "󰍹"
                        color: Theme.blue
                        font.pixelSize: 21
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 3
                        Text {
                            text: choice.modelData
                            font.family: Theme.fontFamily
                            color: Theme.text
                        }
                        Text {
                            Layout.fillWidth: true
                            text: popup.choices[choice.modelData]?.[1] ?? ""
                            font.family: Theme.fontFamily
                            font.pixelSize: 12
                            color: Theme.muted
                            elide: Text.ElideRight
                        }
                    }

                    Text {
                        font.family: Theme.fontFamily
                        visible: choice.modelData === popup.prompt?.current
                        text: "✓"
                        color: Theme.blue
                    }
                }
            }
        }
    }

    Text {
        visible: popup.confirming
        text: popup.prompt?.current ?? ""
        color: Theme.text
        font.family: Theme.fontFamily
    }

    Text {
        visible: popup.confirming
        text: qsTr("Reverting in %1 seconds.").arg(popup.status.displaySeconds)
        color: Theme.muted
        font.family: Theme.fontFamily
    }

    RowLayout {
        Layout.alignment: Qt.AlignRight
        visible: popup.confirming
        WidgetButton {
            text: qsTr("Revert")
            onClicked: popup.status.answerDisplay("Revert")
        }
        WidgetButton {
            text: qsTr("Keep changes")
            onClicked: popup.status.answerDisplay("Keep this display mode")
        }
    }
}
