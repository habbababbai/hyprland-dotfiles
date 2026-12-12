import QtQuick
import QtQuick.Layouts

WidgetPopup {
    id: popup

    required property BarStatus status
    title: qsTr("Caffeinate")
    implicitWidth: 318

    Text {
        Layout.fillWidth: true
        text: popup.status.caffeineDescription
        color: popup.status.caffeineDuration ? Theme.orange : Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 12
        wrapMode: Text.Wrap
    }

    Repeater {
        model: [
            { label: qsTr("Off"), duration: 0 },
            { label: qsTr("15 minutes"), duration: 900 },
            { label: qsTr("30 minutes"), duration: 1800 },
            { label: qsTr("1 hour"), duration: 3600 },
            { label: qsTr("Until turned off"), duration: -1 }
        ]

        WidgetButton {
            required property var modelData
            Layout.fillWidth: true
            leading: true
            checked: popup.status.caffeineDuration === modelData.duration
            text: modelData.label + (popup.status.caffeineDuration === modelData.duration ? "  ✓" : "")
            onClicked: popup.status.setCaffeine(modelData.duration)
        }
    }

    Text {
        font.family: Theme.fontFamily
        Layout.fillWidth: true
        visible: text.length > 0
        text: popup.status.caffeineError
        color: Theme.red
        wrapMode: Text.Wrap
    }
}
