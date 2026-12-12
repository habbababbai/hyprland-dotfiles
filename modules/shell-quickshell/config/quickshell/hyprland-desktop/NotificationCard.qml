import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.Notifications

Rectangle {
    id: card

    required property var entry
    property bool toast: false
    property double now: Date.now()
    signal dismissRequested()

    readonly property Notification notice: entry?.notice ?? null
    readonly property bool capture: /capture|screenshot/i.test(notice?.appName ?? "")
    readonly property color accent: notice?.urgency === NotificationUrgency.Critical
        ? Theme.red : capture ? Theme.orange : Theme.border
    readonly property int minutesAgo: Math.max(0, Math.floor((now - (entry?.received ?? now)) / 60000))
    readonly property string senderIcon: notice?.appIcon
        || DesktopEntries.heuristicLookup(notice?.desktopEntry || notice?.appName || "")?.icon
        || "dialog-information"

    implicitHeight: content.implicitHeight + 20
    radius: 8
    color: "#161b22"
    border.color: accent

    ColumnLayout {
        id: content
        anchors.fill: parent
        anchors.margins: 10
        spacing: 6

        RowLayout {
            Layout.fillWidth: true

            Image {
                Layout.preferredWidth: 18
                Layout.preferredHeight: 18
                source: card.senderIcon.startsWith("/") || card.senderIcon.startsWith("file:")
                    ? card.senderIcon : Quickshell.iconPath(card.senderIcon, true)
            }

            Text {
                font.family: Theme.fontFamily
                font.pixelSize: 13
                Layout.fillWidth: true
                color: Theme.muted
                text: card.notice?.appName || qsTr("Notification")
                textFormat: Text.PlainText
                elide: Text.ElideRight
            }

            Text {
                font.family: Theme.fontFamily
                font.pixelSize: 13
                visible: !card.toast
                text: card.minutesAgo === 0 ? qsTr("Now") : qsTr("%1 min ago").arg(card.minutesAgo)
                color: Theme.muted
            }

            WidgetButton {
                text: "×"
                Accessible.name: qsTr("Dismiss notification")
                onClicked: card.dismissRequested()
            }
        }

        Text {
            font.family: Theme.fontFamily
            font.pixelSize: 13
            Layout.fillWidth: true
            text: card.notice?.summary ?? ""
            textFormat: Text.PlainText
            font.bold: true
            color: Theme.text
            wrapMode: Text.Wrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }

        Text {
            font.family: Theme.fontFamily
            font.pixelSize: 13
            Layout.fillWidth: true
            visible: text.length > 0
            text: card.notice?.body ?? ""
            textFormat: Text.PlainText
            color: Theme.text
            wrapMode: Text.Wrap
            maximumLineCount: card.toast ? 3 : 12
            elide: Text.ElideRight
        }

        Image {
            readonly property string preview: card.capture ? card.notice?.image || "" : ""
            Layout.fillWidth: true
            Layout.preferredHeight: 100
            visible: status === Image.Ready
            source: preview
            sourceSize.width: 360
            sourceSize.height: 120
            asynchronous: true
            fillMode: Image.PreserveAspectFit
        }

        Flow {
            Layout.fillWidth: true
            spacing: 4
            visible: (card.notice?.actions.length ?? 0) > 0

            Repeater {
                model: card.notice?.actions ?? []
                delegate: WidgetButton {
                    required property var modelData
                    text: modelData.text || qsTr("Open")
                    width: Math.min(implicitWidth, parent.width)
                    onClicked: modelData.invoke()
                }
            }
        }
    }
}
