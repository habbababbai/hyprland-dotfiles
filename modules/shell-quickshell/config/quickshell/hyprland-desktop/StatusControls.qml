import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell

RowLayout {
    id: controls
    required property BarStatus status
    property bool nativeNotifications: false
    property alias caffeineAnchor: caffeineControl
    property alias trayAnchor: trayControl
    property alias audioAnchor: audioControl
    property alias wifiAnchor: wifiControl
    signal openWidget(string widget)
    spacing: 2

    component StatusButton: Button {
        font.family: Theme.fontFamily
        id: button
        property color accent: Theme.barStatusIcon
        property string glyph: ""
        property string hint: ""
        property var primaryAction: null
        property var alternate: null
        implicitWidth: contentItem.implicitWidth + 12
        implicitHeight: Theme.barControlHeight
        topPadding: 0
        bottomPadding: 0
        Accessible.name: hint
        background: Rectangle {
            radius: 5
            color: button.hovered ? Theme.border : "transparent"
        }
        contentItem: RowLayout {
            spacing: 4

            BarStatusGlyph {
                Layout.alignment: Qt.AlignVCenter
                color: button.accent
                text: button.glyph
            }

            Text {
                visible: text.length > 0
                text: button.text
                color: Theme.text
                textFormat: Text.PlainText
                verticalAlignment: Text.AlignVCenter
                font.pixelSize: 13
                font.family: Theme.fontFamily
            }
        }
        onClicked: primaryAction?.()
        TapHandler {
            acceptedButtons: Qt.RightButton
            onTapped: button.alternate?.()
        }
    }

    StatusButton {
        id: trayControl
        accent: Theme.blue
        glyph: ""
        text: qsTr("Tray")
        hint: controls.status.trayCount < 0 ? qsTr("Open tray apps")
            : qsTr("Open tray apps (%1)").arg(controls.status.trayCount)
        primaryAction: () => controls.openWidget("tray")
    }
    StatusButton {
        id: audioControl
        accent: audio?.muted ? Theme.orange : Theme.blue
        readonly property var audio: controls.status.audio
        visible: !!audio
        glyph: audio?.muted ? "" : ""
        text: audio?.muted ? qsTr("Muted") : Math.round((audio?.volume ?? 0) * 100) + "%"
        hint: qsTr("Left click to switch output · Right click to mute")
        primaryAction: () => controls.openWidget("audio")
        alternate: () => { if (audio) audio.muted = !audio.muted; }
    }
    StatusButton {
        glyph: ""
        hint: qsTr("Left click to browse clipboard · Right click to clear")
        primaryAction: () => controls.openWidget("clipboard")
        alternate: () => controls.openWidget("clearClipboard")
    }
    StatusButton {
        glyph: controls.status.capture.class === "recording" ? "" : ""
        text: controls.status.capture.text?.trim() ?? ""
        hint: qsTr("Screenshot or record")
        accent: controls.status.capture.class === "recording" ? Theme.red : Theme.barStatusIcon
        primaryAction: () => controls.openWidget("capture")
    }
    StatusButton {
        visible: !controls.nativeNotifications
        readonly property string badge: (controls.status.notifications.text ?? "").replace(/<[^>]*>/g, "")
        glyph: badge.split(" ")[0]
        text: badge.slice(glyph.length).trim()
        hint: qsTr("Notifications · Right click to toggle Do Not Disturb")
        primaryAction: () => controls.status.launch([controls.status.widgets + "waybar-notifications"], [controls.status.setup + "desktop-menu.py", "notifications"])
        alternate: () => controls.status.launch(["makoctl", "mode", "-t", "do-not-disturb"])
    }
    StatusButton {
        id: caffeineControl
        accent: controls.status.caffeineDuration !== 0 ? Theme.orange : Theme.barStatusIcon
        glyph: ""
        hint: qsTr("Caffeine")
        primaryAction: () => controls.openWidget("caffeine")
    }
    StatusButton {
        glyph: ""
        hint: qsTr("Open Thunderbird")
        primaryAction: () => controls.status.launch(["python3", controls.status.setup + "desktop-menu.py", "mail"])
    }
    StatusButton {
        id: wifiControl
        accent: controls.status.wifi ? Theme.blue : Theme.orange
        glyph: controls.status.wifi ? "" : "󰖪"
        hint: controls.status.wifi || qsTr("Wi-Fi disconnected")
        primaryAction: () => controls.openWidget("wifi")
    }
    StatusButton {
        visible: controls.status.battery?.isPresent ?? false
        glyph: ""
        accent: percent <= 15 ? Theme.red : Theme.green
        readonly property int percent: Math.round((controls.status.battery?.percentage ?? 0) * 100)
        text: percent + "%"
        hint: qsTr("Battery")
    }
    StatusButton {
        glyph: ""
        accent: controls.status.night.class === "scheduled" ? Theme.orange : Theme.barStatusIcon
        hint: controls.status.night.tooltip ?? qsTr("Night light")
        primaryAction: () => controls.status.launch([controls.status.nightLight, "toggle"])
    }
}
