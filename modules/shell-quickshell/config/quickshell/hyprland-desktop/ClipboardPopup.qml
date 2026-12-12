import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io

CenteredWidget {
    id: clipboard

    property bool confirmClear: false
    property var entries: []
    property string selected: ""
    property var preview: ({})
    property string errorMessage: ""
    readonly property var matches: entries.filter(entry =>
        entry.label.toLocaleLowerCase().includes(search.text.trim().toLocaleLowerCase()))

    title: confirmClear ? qsTr("Clear clipboard history?") : qsTr("Clipboard history")
    implicitWidth: Math.min(780, (screen?.width ?? 804) - 24)
    initialFocus: confirmClear ? cancelButton : search

    onVisibleChanged: {
        if (visible) {
            selected = "";
            preview = {};
            errorMessage = "";
            search.clear();
            history.running = true;
        } else {
            confirmClear = false;
            entries = [];
            selected = "";
            preview = {};
            readPreview.running = false;
        }
    }

    function select(id) {
        selected = id;
        preview = {};
        readPreview.exec(["python3", "-B", Quickshell.shellPath("clipboard_widget_preview.py"), id]);
    }

    function copy() {
        if (!selected)
            return;
        const id = selected;
        dismissed();
        Quickshell.execDetached({command: ["sh", "-c",
            'printf "%s\\n" "$1" | cliphist decode | wl-copy', "clipboard-copy", id]});
    }

    function remove(id) {
        if (selected === id) {
            selected = "";
            preview = {};
        }
        editHistory.exec(["sh", "-c", 'printf "%s\\n" "$1" | cliphist delete', "clipboard-delete", id]);
    }

    Process {
        id: history
        command: ["cliphist", "list"]
        stdout: StdioCollector {
            onStreamFinished: {
                if (!clipboard.visible)
                    return;
                clipboard.entries = text.split("\n").map(line => {
                    const tab = line.indexOf("\t");
                    return tab < 1 ? null : {id: line.slice(0, tab), label: line.slice(tab + 1)};
                }).filter(entry => entry && /^\d+$/.test(entry.id));
            }
        }
    }
    Process {
        id: readPreview
        stdout: StdioCollector {
            onStreamFinished: {
                if (!clipboard.visible || !clipboard.selected)
                    return;
                try {
                    clipboard.preview = JSON.parse(text);
                } catch (error) {
                    clipboard.preview = {};
                }
            }
        }
    }
    Process {
        id: editHistory
        onExited: exitCode => {
            clipboard.errorMessage = exitCode === 0 ? "" : qsTr("Could not update clipboard history.");
            if (clipboard.visible)
                history.running = true;
        }
    }

    RowLayout {
        Layout.fillWidth: true
        visible: !clipboard.confirmClear
        TextField {
            id: search
            Layout.fillWidth: true
            placeholderText: qsTr("Search clipboard history")
            color: Theme.text
            placeholderTextColor: Theme.muted
            font.family: Theme.fontFamily
            padding: 8
            background: Rectangle {
                radius: 7
                color: "#161b22"
                border.color: search.activeFocus ? Theme.blue : Theme.border
            }
            onAccepted: {
                if (!clipboard.selected && clipboard.matches.length)
                    clipboard.selected = clipboard.matches[0].id;
                clipboard.copy();
            }
        }
        WidgetButton {
            text: qsTr("Clear")
            onClicked: clipboard.confirmClear = true
        }
    }

    RowLayout {
        Layout.fillWidth: true
        visible: !clipboard.confirmClear
        spacing: 8

        ListView {
            Layout.fillWidth: true
            Layout.preferredHeight: 300
            Layout.preferredWidth: 350
            clip: true
            model: clipboard.matches
            ScrollBar.vertical: ScrollBar {}

            delegate: RowLayout {
                required property var modelData
                width: ListView.view.width
                spacing: 2

                WidgetButton {
                    Layout.fillWidth: true
                    leading: true
                    checked: clipboard.selected === modelData.id
                    text: modelData.label
                    onClicked: clipboard.select(modelData.id)
                }
                WidgetButton {
                    text: "×"
                    Accessible.name: qsTr("Delete entry")
                    onClicked: clipboard.remove(modelData.id)
                }
            }
        }

        Rectangle {
            Layout.fillWidth: true
            Layout.preferredWidth: 360
            Layout.preferredHeight: 300
            radius: 8
            color: Qt.alpha("#010409", 0.36)
            border.color: Theme.border

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 10

                Text {
                    font.family: Theme.fontFamily
                    text: qsTr("Preview")
                    color: Theme.text
                    font.bold: true
                }

                Image {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    visible: !!clipboard.preview.image
                    source: clipboard.preview.image ?? ""
                    fillMode: Image.PreserveAspectFit
                }

                Flickable {
                    id: textPreview
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    visible: !clipboard.preview.image
                    clip: true
                    contentHeight: previewText.implicitHeight
                    contentWidth: width
                    Text {
                        id: previewText
                        width: textPreview.width
                        text: clipboard.preview.text || qsTr("Select an entry to preview")
                        color: Theme.muted
                        textFormat: Text.PlainText
                        wrapMode: Text.Wrap
                        font.family: Theme.fontFamily
                    }
                }
            }
        }
    }

    Text {
        font.family: Theme.fontFamily
        visible: text.length > 0
        text: clipboard.errorMessage
        color: Theme.red
    }

    RowLayout {
        Layout.alignment: Qt.AlignRight
        WidgetButton {
            id: cancelButton
            text: clipboard.confirmClear ? qsTr("Cancel") : qsTr("Close")
            onClicked: {
                if (clipboard.confirmClear)
                    clipboard.confirmClear = false;
                else
                    clipboard.dismissed();
            }
        }
        WidgetButton {
            text: clipboard.confirmClear ? qsTr("Clear") : qsTr("Copy")
            ink: clipboard.confirmClear ? Theme.red : Theme.text
            enabled: clipboard.confirmClear || !!clipboard.selected
            onClicked: {
                if (clipboard.confirmClear) {
                    clipboard.confirmClear = false;
                    clipboard.selected = "";
                    clipboard.preview = {};
                    editHistory.exec(["cliphist", "wipe"]);
                } else {
                    clipboard.copy();
                }
            }
        }
    }
}
