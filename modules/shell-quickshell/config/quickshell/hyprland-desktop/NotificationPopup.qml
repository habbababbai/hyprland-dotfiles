import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell

AnchoredPreviewPopup {
    id: popup

    focusItem: body
    required property NotificationPreview state

    implicitWidth: 400
    implicitHeight: 460
    color: "transparent"

    property var collapsed: ({})
    readonly property var rows: {
        if (!state)
            return [];
        if (!state.grouped)
            return state.history;
        const groups = new Map();
        for (const entry of state.history) {
            const sender = entry.notice.appName || qsTr("Notification");
            if (!groups.has(sender))
                groups.set(sender, []);
            groups.get(sender).push(entry);
        }
        const result = [];
        for (const [sender, entries] of groups) {
            result.push({ sender: sender, count: entries.length });
            if (collapsed[sender] !== true)
                Array.prototype.push.apply(result, entries);
        }
        return result;
    }

    onVisibleChanged: {
        if (visible && state)
            state.unread = 0;
    }

    FocusScope {
        id: body
        anchors.fill: parent
        focus: true
        Keys.onEscapePressed: popup.dismissed()

        Rectangle {
            anchors.fill: parent
            color: Qt.alpha(Theme.base, 0.94)
            border.width: 1
            border.color: Qt.alpha(Theme.border, 0.94)
            radius: 14

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12

                Text {
                    Layout.fillWidth: true
                    text: qsTr("Notifications")
                    color: Theme.blue
                    font.family: Theme.fontFamily
                    font.pixelSize: 19
                    font.bold: true
                }

                RowLayout {
                    Layout.fillWidth: true

                    WidgetButton {
                        text: popup.state?.dnd ? qsTr("DND on") : qsTr("DND off")
                        Accessible.name: qsTr("Do Not Disturb")
                        checked: popup.state?.dnd ?? false
                        ink: checked ? Theme.orange : Theme.text
                        onClicked: if (popup.state) popup.state.dnd = !popup.state.dnd
                    }

                    WidgetButton {
                        text: popup.state?.grouped ? qsTr("Grouped") : qsTr("Timeline")
                        onClicked: popup.state.grouped = !popup.state.grouped
                    }

                    Item { Layout.fillWidth: true }

                    WidgetButton {
                        text: qsTr("Clear all")
                        ink: enabled ? Theme.orange : Theme.muted
                        enabled: (popup.state?.history.length ?? 0) > 0
                        onClicked: popup.state.clear()
                    }
                }

                Text {
                    Layout.alignment: Qt.AlignHCenter
                    visible: popup.rows.length === 0
                    text: qsTr("No notifications")
                    font.family: Theme.fontFamily
                    font.pixelSize: 13
                    color: Theme.muted
                }

                ListView {
                    id: list
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    spacing: 6
                    model: popup.rows
                    ScrollBar.vertical: ScrollBar {}

                    delegate: Loader {
                        required property var modelData
                        width: list.width - 12
                        sourceComponent: modelData.notice ? notification : group

                        Component {
                            id: notification
                            NotificationCard {
                                entry: modelData
                                now: popup.state?.now ?? Date.now()
                                onDismissRequested: notice?.dismiss()
                            }
                        }

                        Component {
                            id: group
                            WidgetButton {
                                text: (popup.collapsed[modelData.sender] === true ? "▸ " : "▾ ")
                                    + modelData.sender + " (" + modelData.count + ")"
                                onClicked: {
                                    const sender = modelData.sender;
                                    const next = Object.assign(Object.create(null), popup.collapsed);
                                    next[sender] = next[sender] !== true;
                                    popup.collapsed = next;
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
