import QtQuick
import QtQuick.Layouts

FocusScope {
    id: frame

    required property string title
    property Component headerAction
    property url headerIcon
    default property alias body: body.data
    signal dismissed()

    focus: true
    implicitHeight: heading.implicitHeight + body.implicitHeight + 35
    Keys.onEscapePressed: dismissed()

    data: [Rectangle {
        anchors.fill: parent
        color: Qt.alpha(Theme.base, 0.68)
        border.width: 1
        border.color: Qt.alpha(Theme.border, 0.94)
        radius: 14
    },

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 13
        spacing: 9

        RowLayout {
            id: heading
            Layout.fillWidth: true

            Image {
                visible: frame.headerIcon.toString().length > 0
                Layout.preferredWidth: 18
                Layout.preferredHeight: 18
                source: frame.headerIcon
                fillMode: Image.PreserveAspectFit
            }

            Text {
                Layout.fillWidth: true
                text: frame.title
                font.family: Theme.fontFamily
                font.pixelSize: 19
                font.bold: true
                color: Theme.blue
                textFormat: Text.PlainText
            }
            Loader {
                sourceComponent: frame.headerAction
            }
        }

        ColumnLayout {
            id: body
            Layout.fillWidth: true
            spacing: 8
        }
    }]
}
