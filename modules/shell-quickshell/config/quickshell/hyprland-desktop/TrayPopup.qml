import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.SystemTray

WidgetPopup {
    id: popup

    readonly property var items: visible ? SystemTray.items.values.filter(item =>
        !item.id.toLowerCase().includes("nm-applet")) : []
    property var selectedItem: null
    property var menuPath: []
    readonly property bool inMenu: menuPath.length > 0
    // The path changes before Instantiator has created the next opener.
    readonly property var currentOpener: inMenu && openers.count === menuPath.length
        ? openers.objectAt(openers.count - 1) : null

    title: inMenu ? selectedItem?.title || qsTr("Tray") : qsTr("Tray")
    implicitWidth: 314

    headerAction: WidgetButton {
        visible: popup.inMenu
        text: "‹"
        Accessible.name: qsTr("Back")
        onClicked: popup.back()
    }

    onVisibleChanged: {
        if (!visible) {
            menuPath = [];
            selectedItem = null;
        }
    }

    function back() {
        menuPath = menuPath.slice(0, -1);
        if (!inMenu)
            selectedItem = null;
    }

    function showMenu(item) {
        if (item.hasMenu && item.menu) {
            selectedItem = item;
            menuPath = [item.menu];
        }
    }

    Instantiator {
        id: openers
        model: popup.menuPath.length
        delegate: QsMenuOpener {
            required property int index
            menu: popup.menuPath[index] ?? null
        }
    }

    ScrollView {
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(560, Math.max(255, rows.implicitHeight))
        contentWidth: availableWidth
        clip: true

        ColumnLayout {
            id: rows
            width: parent.width
            spacing: 2

            Repeater {
                model: popup.inMenu ? [] : popup.items

                RowLayout {
                    required property var modelData
                    Layout.fillWidth: true
                    spacing: 4

                    WidgetButton {
                        id: appButton
                        Layout.fillWidth: true
                        text: modelData.title || modelData.tooltipTitle || modelData.id
                        onClicked: {
                            if (modelData.hasMenu) {
                                popup.showMenu(modelData);
                            } else {
                                const item = modelData;
                                popup.dismissed();
                                item.activate();
                            }
                        }
                        contentItem: RowLayout {
                            spacing: 9

                            Image {
                                Layout.preferredWidth: 20
                                Layout.preferredHeight: 20
                                source: modelData.icon || Quickshell.iconPath("application-x-executable-symbolic")
                                sourceSize.width: 40
                                sourceSize.height: 40
                                fillMode: Image.PreserveAspectFit
                                mipmap: true
                            }
                            Text {
                                Layout.fillWidth: true
                                text: appButton.text
                                font.family: Theme.fontFamily
                                font.pixelSize: 13
                                color: Theme.text
                                elide: Text.ElideRight
                                textFormat: Text.PlainText
                            }
                        }
                        TapHandler {
                            acceptedButtons: Qt.RightButton
                            onTapped: popup.showMenu(modelData)
                        }
                        TapHandler {
                            acceptedButtons: Qt.MiddleButton
                            onTapped: {
                                const item = modelData;
                                popup.dismissed();
                                item.secondaryActivate();
                            }
                        }
                    }

                    WidgetButton {
                        visible: modelData.hasMenu
                        text: "⋯"
                        Accessible.name: qsTr("App menu")
                        onClicked: popup.showMenu(modelData)
                    }
                }
            }

            WidgetButton {
                Layout.fillWidth: true
                visible: popup.menuPath.length === 1 && !!popup.selectedItem && !popup.selectedItem.onlyMenu
                text: qsTr("Open application")
                leading: true
                ink: Theme.blue
                onClicked: {
                    const item = popup.selectedItem;
                    popup.dismissed();
                    item?.activate();
                }
            }

            Repeater {
                model: popup.currentOpener?.children ?? null

                Loader {
                    id: menuRow
                    required property var modelData
                    Layout.fillWidth: true
                    sourceComponent: modelData.isSeparator ? separator : action

                    Component {
                        id: separator
                        Rectangle {
                            implicitHeight: 1
                            color: Theme.border
                        }
                    }

                    Component {
                        id: action
                        WidgetButton {
                            leading: true
                            enabled: menuRow.modelData.enabled
                            text: (menuRow.modelData.checkState === Qt.Checked ? "✓  " : "")
                                + menuRow.modelData.text + (menuRow.modelData.hasChildren ? "  ›" : "")
                            onClicked: {
                                const entry = menuRow.modelData;
                                if (entry.hasChildren) {
                                    popup.menuPath = [...popup.menuPath, entry];
                                } else {
                                    entry.triggered();
                                    popup.dismissed();
                                }
                            }
                        }
                    }
                }
            }

            Text {
                font.family: Theme.fontFamily
                Layout.fillWidth: true
                visible: !popup.inMenu && popup.items.length === 0
                text: qsTr("No tray apps are registered")
                color: Theme.muted
            }
        }
    }
}
