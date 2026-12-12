import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

CenteredWidget {
    id: popup

    title: qsTr("Applications")
    implicitWidth: Math.min(494, (screen?.width ?? 518) - 24)
    initialFocus: search

    readonly property var matches: {
        if (!visible)
            return [];
        const query = normalize(search.text).trim().split(/\s+/).join(" ");
        return DesktopEntries.applications.values.filter(app => !app.noDisplay && app.name)
            .map(app => ({app, rank: rank(app, query)}))
            .filter(entry => entry.rank >= 0)
            .sort((a, b) => a.rank - b.rank
                || normalize(a.app.name).localeCompare(normalize(b.app.name))
                || a.app.id.localeCompare(b.app.id))
            .map(entry => entry.app);
    }

    onVisibleChanged: if (visible) search.clear()
    onMatchesChanged: results.currentIndex = matches.length > 0 ? 0 : -1

    function normalize(value) {
        return value.toLocaleLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "");
    }

    function rank(app, query) {
        const name = normalize(app.name);
        if (!query || name === query)
            return 0;
        if (name.startsWith(query))
            return 1;
        const terms = query.split(" ");
        const words = name.split(/\s+/);
        if (terms.every(term => words.some(word => word.startsWith(term))))
            return 2;
        if (terms.every(term => name.includes(term)))
            return 3;
        const aliases = app.id === "org.gnome.Settings" ? "ubuntu settings system settings" : "";
        const metadata = normalize([name, aliases, app.id, app.genericName, app.comment, ...app.keywords].join(" "));
        return terms.every(term => metadata.includes(term)) ? 4 : -1;
    }

    function launch(app) {
        if (!app || launchRequest.running)
            return;
        // GNOME Settings rejects non-GNOME sessions when D-Bus activates it.
        if (app.id === "org.gnome.Settings" || app.command[0] === "gnome-control-center") {
            Quickshell.execDetached({
                command: app.command.length ? app.command : ["gnome-control-center"],
                environment: {XDG_CURRENT_DESKTOP: "GNOME"}
            });
        } else {
            launchRequest.entry = app;
            launchRequest.exec(["gtk-launch", app.id]);
        }
        popup.dismissed();
    }

    Process {
        id: launchRequest
        property var entry
        onExited: code => {
            // Keep normal desktop activation, including terminal and D-Bus support.
            if (code !== 0 && entry && !entry.runInTerminal && entry.command.length)
                entry.execute();
            entry = null;
        }
    }

    TextField {
        id: search
        Layout.fillWidth: true
        placeholderText: qsTr("Search applications")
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

        onAccepted: popup.launch(popup.matches[results.currentIndex])
        Keys.onDownPressed: results.incrementCurrentIndex()
        Keys.onUpPressed: results.decrementCurrentIndex()
    }

    ListView {
        id: results
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(contentHeight, 390, (popup.screen?.height ?? 650) - 190)
        model: popup.matches
        clip: true
        ScrollBar.vertical: ScrollBar {}

        delegate: WidgetButton {
            id: row
            required property var modelData
            required property int index
            width: ListView.view.width
            implicitHeight: 44
            checked: index === results.currentIndex
            onClicked: popup.launch(modelData)

            contentItem: RowLayout {
                spacing: 11

                Item {
                    Layout.preferredWidth: 24
                    Layout.preferredHeight: 24

                    Image {
                        id: appIcon
                        anchors.fill: parent
                        readonly property string iconName: row.modelData.icon
                        source: iconName.startsWith("/") ? "file://" + iconName
                            : iconName ? Quickshell.iconPath(iconName, true) : ""
                        sourceSize.width: 48
                        sourceSize.height: 48
                        fillMode: Image.PreserveAspectFit
                        mipmap: true
                    }

                    Text {
                        anchors.centerIn: parent
                        visible: appIcon.status !== Image.Ready
                        text: row.modelData.name.charAt(0).toUpperCase()
                        color: Theme.blue
                        font.family: Theme.fontFamily
                        font.pixelSize: 16
                    }
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 2

                    Text {
                        Layout.fillWidth: true
                        text: row.modelData.name
                        color: Theme.text
                        font.family: Theme.fontFamily
                        font.pixelSize: 13
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                    Text {
                        Layout.fillWidth: true
                        text: (row.modelData.comment || row.modelData.genericName || "").split(/\\n|\n/)[0].trim()
                        visible: text.length > 0 && text !== row.modelData.name
                        color: Theme.muted
                        font.family: Theme.fontFamily
                        font.pixelSize: 12
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                }
            }
        }
    }

    Text {
        visible: popup.matches.length === 0
        text: qsTr("No matching applications")
        color: Theme.muted
        font.family: Theme.fontFamily
    }
}
