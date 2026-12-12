import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Hyprland

CenteredWidget {
    id: popup

    required property HyprlandToplevel focusedWindow
    property bool cycling: false
    property var recent: []
    readonly property string selectedAddress: matches[results.currentIndex]?.address ?? ""
    readonly property var matches: {
        if (!visible)
            return [];
        const words = search.text.trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
        const entries = cycling ? recent : Hyprland.toplevels.values
            .filter(window => !!window.address)
            .sort((a, b) => (a.monitor?.id ?? 0) - (b.monitor?.id ?? 0)
                || (a.workspace?.id ?? 0) - (b.workspace?.id ?? 0)
                || appName(a).localeCompare(appName(b)));
        return entries.filter(window => window && words.every(word =>
            [window.title, appName(window), location(window)].join(" ").toLocaleLowerCase().includes(word)));
    }

    title: cycling ? qsTr("Switch apps") : qsTr("Switch windows")
    implicitWidth: Math.min(494, (screen?.width ?? 518) - 24)
    initialFocus: search

    onVisibleChanged: {
        if (visible) {
            cycling = false;
            recent = [];
            search.clear();
        }
    }

    onMatchesChanged: results.currentIndex = matches.length > 0 ? 0 : -1

    function appName(window) {
        return window?.lastIpcObject?.initialClass || window?.wayland?.appId
            || window?.lastIpcObject?.class || qsTr("Application");
    }

    function location(window) {
        if (!window)
            return "";
        return qsTr("%1 · Workspace %2").arg(window.monitor?.name ?? qsTr("Other windows"))
            .arg(window.workspace?.name ?? "");
    }

    function cycle(step) {
        if (!cycling) {
            const active = focusedWindow;
            const ordered = Hyprland.toplevels.values.filter(window => !!window.address).sort((a, b) => {
                if (a === active || b === active)
                    return a === active ? -1 : 1;
                const ar = a.lastIpcObject?.focusHistoryID ?? -1;
                const br = b.lastIpcObject?.focusHistoryID ?? -1;
                return (ar < 0 ? Infinity : ar) - (br < 0 ? Infinity : br);
            });
            const seen = new Set();
            recent = ordered.filter(window => {
                const key = window.lastIpcObject?.initialClass || window.wayland?.appId || window.address;
                if (seen.has(key))
                    return false;
                seen.add(key);
                return true;
            });
            search.clear();
            cycling = true;
            results.currentIndex = matches.indexOf(active);
            if (results.currentIndex < 0)
                results.currentIndex = step > 0 ? -1 : 0;
        }
        if (matches.length)
            results.currentIndex = (results.currentIndex + step + matches.length) % matches.length;
    }

    function activate(window) {
        if (window?.address && Hyprland.toplevels.values.includes(window)) {
            const address = window.address;
            dismissed();
            Hyprland.dispatch("focuswindow address:0x" + address);
        }
    }

    function commit() {
        if (!cycling)
            return;
        const window = matches[results.currentIndex];
        if (window)
            activate(window);
        else
            dismissed();
    }

    TextField {
        id: search
        Layout.fillWidth: true
        placeholderText: popup.cycling ? qsTr("Search open apps") : qsTr("Search windows")
        color: Theme.text
        placeholderTextColor: Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 13
        padding: 8

        background: Rectangle {
            radius: 7
            color: "#161b22"
            border.color: search.activeFocus ? Theme.blue : Theme.border
        }

        onAccepted: popup.activate(popup.matches[results.currentIndex])
        Keys.onDownPressed: results.incrementCurrentIndex()
        Keys.onUpPressed: results.decrementCurrentIndex()
    }

    ListView {
        id: results
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(contentHeight, 480, (popup.screen?.height ?? 730) - 190)
        model: popup.matches
        clip: true
        ScrollBar.vertical: ScrollBar {}

        delegate: ColumnLayout {
            id: row
            required property HyprlandToplevel modelData
            required property int index
            width: ListView.view.width
            spacing: 2

            Text {
                Layout.fillWidth: true
                visible: !popup.cycling && (row.index === 0
                    || popup.location(row.modelData) !== popup.location(popup.matches[row.index - 1]))
                text: popup.location(row.modelData)
                font.family: Theme.fontFamily
                font.pixelSize: 12
                color: Theme.blue
                textFormat: Text.PlainText
            }

            WidgetButton {
                Layout.fillWidth: true
                implicitHeight: 44
                checked: row.index === results.currentIndex
                onClicked: popup.activate(row.modelData)

                contentItem: RowLayout {
                    spacing: 10
                    Image {
                        readonly property string icon: DesktopEntries.heuristicLookup(popup.appName(row.modelData))?.icon ?? ""
                        source: icon.startsWith("/") ? "file://" + icon
                            : Quickshell.iconPath(icon, "application-x-executable")
                        Layout.preferredWidth: 24
                        Layout.preferredHeight: 24
                        fillMode: Image.PreserveAspectFit
                        sourceSize.width: 48
                        sourceSize.height: 48
                        mipmap: true
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2

                        Text {
                            Layout.fillWidth: true
                            text: row.modelData.title || popup.appName(row.modelData)
                            color: Theme.text
                            font.family: Theme.fontFamily
                            font.pixelSize: 13
                            elide: Text.ElideRight
                            textFormat: Text.PlainText
                        }
                        Text {
                            Layout.fillWidth: true
                            text: popup.appName(row.modelData)
                            visible: text !== row.modelData.title
                            color: Theme.muted
                            font.family: Theme.fontFamily
                            font.pixelSize: 12
                            elide: Text.ElideRight
                            textFormat: Text.PlainText
                        }
                    }

                    Text {
                        font.family: Theme.fontFamily
                        visible: row.modelData === popup.focusedWindow
                        text: "✓"
                        color: Theme.blue
                    }
                }
            }
        }
    }

    Text {
        visible: popup.matches.length === 0
        text: search.text.length > 0 ? qsTr("No matching windows") : qsTr("No open windows")
        color: Theme.muted
        font.family: Theme.fontFamily
    }
}
