import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Services.Mpris

WidgetPopup {
    id: mediaPanel

    required property MprisPlayer player
    readonly property string artUrl: player?.trackArtUrl ?? ""
    readonly property var presets: ["Mini", "Compact", "Large"]
    readonly property string backend: Quickshell.shellPath("media_widget_backend.py")
    readonly property bool mini: presetIndex === 0
    readonly property bool large: presetIndex === 2
    readonly property int artSize: mini ? 42 : large ? 218 : 96
    property int presetIndex: 1
    property var artwork: ({})
    property var routes: ({outputs: []})
    property real position: 0

    title: qsTr("Spotify")
    implicitWidth: 408

    function backendCommand(operation, args) {
        return ["python3", "-B", backend, operation, ...args];
    }

    function setPreset(name) {
        const index = presets.findIndex(value => value.toLowerCase() === name.toLowerCase());
        if (index >= 0) {
            presetIndex = index;
            presetQuery.exec(backendCommand("preset", [presets[index]]));
        }
    }

    function timestamp(value) {
        const seconds = Math.max(0, Math.floor(value));
        return Math.floor(seconds / 60) + ":" + String(seconds % 60).padStart(2, "0");
    }

    function loadArt() {
        artwork = {};
        if (visible && artUrl)
            artQuery.exec(backendCommand("art", [artUrl]));
    }

    function updateRoutes() {
        if (visible && large && player && !routeQuery.running)
            routeQuery.exec(backendCommand("routes", [player.dbusName]));
    }

    onArtUrlChanged: loadArt()
    onPresetIndexChanged: updateRoutes()
    onVisibleChanged: {
        if (visible) {
            presetQuery.exec(backendCommand("preset", []));
            position = player?.position ?? 0;
            loadArt();
            updateRoutes();
        } else {
            routes = {outputs: []};
            artQuery.running = false;
        }
    }

    headerAction: WidgetComboBox {
        model: mediaPanel.presets
        currentIndex: mediaPanel.presetIndex
        implicitWidth: 115
        onActivated: index => mediaPanel.setPreset(mediaPanel.presets[index])
    }

    Process {
        id: presetQuery
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    const value = mediaPanel.presets.indexOf(JSON.parse(text).preset);
                    if (value >= 0)
                        mediaPanel.presetIndex = value;
                } catch (error) {
                    // Retain the current preset if the helper is unavailable.
                }
            }
        }
    }
    Process {
        id: artQuery
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    mediaPanel.artwork = JSON.parse(text);
                } catch (error) {
                    mediaPanel.artwork = {};
                }
            }
        }
    }
    Process {
        id: routeQuery
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    mediaPanel.routes = JSON.parse(text);
                } catch (error) {
                    mediaPanel.routes = {outputs: []};
                }
            }
        }
    }

    Timer {
        interval: 500
        running: mediaPanel.visible && !mediaPanel.mini
        repeat: true
        onTriggered: if (!seek.pressed && !seekDelay.running) mediaPanel.position = mediaPanel.player?.position ?? 0
    }
    Timer {
        interval: 1500
        running: mediaPanel.visible && mediaPanel.large
        repeat: true
        onTriggered: mediaPanel.updateRoutes()
    }

    component TransportButton: WidgetButton {
        property bool primary: false
        labelSize: primary ? 32 : 28
        implicitWidth: primary ? 48 : 42
        implicitHeight: 40
        ink: !enabled ? Theme.muted : hovered || down ? Theme.blue : primary ? Theme.spotify : Theme.text
    }

    component Detail: Text {
        Layout.fillWidth: true
        color: Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 12
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: trackCard.implicitHeight + 18
        color: Qt.alpha(mediaPanel.artwork.tint ? Qt.tint(Theme.base, Qt.alpha(mediaPanel.artwork.tint, 0.8)) : "#161b22", 0.90)
        radius: 9

        GridLayout {
            id: trackCard
            anchors.fill: parent
            anchors.margins: 9
            columns: mediaPanel.large ? 1 : mediaPanel.mini ? 3 : 2
            columnSpacing: 10

            Rectangle {
                Layout.preferredWidth: mediaPanel.artSize
                Layout.preferredHeight: mediaPanel.artSize
                Layout.alignment: Qt.AlignHCenter
                radius: 7
                color: "#21262d"

                BarGlyph {
                    anchors.centerIn: parent
                    visible: art.status !== Image.Ready
                    text: ""
                    color: Theme.muted
                    font.pixelSize: 25
                }
                Image {
                    id: art
                    anchors.fill: parent
                    source: mediaPanel.artwork.art ?? ""
                    fillMode: Image.PreserveAspectFit
                    mipmap: true
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                Detail {
                    text: mediaPanel.player?.trackTitle || qsTr("No track playing")
                    color: Theme.text
                    font.pixelSize: 15
                    font.bold: true
                }
                Detail { text: mediaPanel.player?.trackArtist ?? ""; visible: text.length > 0 }
                Detail { text: mediaPanel.player?.trackAlbum ?? ""; visible: !mediaPanel.mini && text.length > 0 }
            }

            RowLayout {
                visible: mediaPanel.mini
                TransportButton {
                    primary: true
                    Accessible.name: mediaPanel.player?.isPlaying ? qsTr("Pause") : qsTr("Play")
                    text: mediaPanel.player?.isPlaying ? "" : ""
                    enabled: mediaPanel.player?.canTogglePlaying ?? false
                    onClicked: mediaPanel.player.togglePlaying()
                }
                TransportButton {
                    Accessible.name: qsTr("Next track")
                    text: ""
                    enabled: mediaPanel.player?.canGoNext ?? false
                    onClicked: mediaPanel.player.next()
                }
            }
        }
    }

    RowLayout {
        Layout.alignment: Qt.AlignHCenter
        visible: !mediaPanel.mini
        spacing: 5
        TransportButton {
            Accessible.name: qsTr("Previous track")
            text: ""
            enabled: mediaPanel.player?.canGoPrevious ?? false
            onClicked: mediaPanel.player.previous()
        }
        TransportButton {
            primary: true
            Accessible.name: mediaPanel.player?.isPlaying ? qsTr("Pause") : qsTr("Play")
            text: mediaPanel.player?.isPlaying ? "" : ""
            enabled: mediaPanel.player?.canTogglePlaying ?? false
            onClicked: mediaPanel.player.togglePlaying()
        }
        TransportButton {
            Accessible.name: qsTr("Next track")
            text: ""
            enabled: mediaPanel.player?.canGoNext ?? false
            onClicked: mediaPanel.player.next()
        }
    }

    RowLayout {
        Layout.fillWidth: true
        visible: !mediaPanel.mini
        Detail { Layout.fillWidth: false; text: mediaPanel.timestamp(seek.pressed ? seek.value : mediaPanel.position) }
        WidgetSlider {
            id: seek
            Layout.fillWidth: true
            to: mediaPanel.player?.length || 1
            sourceValue: mediaPanel.position
            enabled: !!mediaPanel.player?.canSeek && !!mediaPanel.player?.positionSupported && !!mediaPanel.player?.lengthSupported
            onMoved: {
                mediaPanel.position = value;
                if (!pressed) seekDelay.restart();
            }
            onPressedChanged: {
                if (pressed) seekDelay.stop();
                else if (enabled) seekDelay.restart();
            }
        }
        Detail { Layout.fillWidth: false; text: mediaPanel.timestamp(mediaPanel.player?.length ?? 0) }
    }
    Timer {
        id: seekDelay
        interval: 90
        onTriggered: if (seek.enabled && mediaPanel.visible && mediaPanel.player) mediaPanel.player.position = seek.value
    }

    RowLayout {
        Layout.alignment: Qt.AlignHCenter
        visible: !mediaPanel.mini
        WidgetButton {
            text: mediaPanel.player?.shuffle ? qsTr("Shuffle on") : qsTr("Shuffle off")
            enabled: mediaPanel.player?.shuffleSupported ?? false
            onClicked: mediaPanel.player.shuffle = !mediaPanel.player.shuffle
        }
        WidgetButton {
            text: mediaPanel.player?.loopState === MprisLoopState.Track ? qsTr("Repeat track")
                : mediaPanel.player?.loopState === MprisLoopState.Playlist ? qsTr("Repeat all") : qsTr("Repeat off")
            enabled: mediaPanel.player?.loopSupported ?? false
            onClicked: {
                const state = mediaPanel.player.loopState;
                mediaPanel.player.loopState = state === MprisLoopState.None ? MprisLoopState.Playlist
                    : state === MprisLoopState.Playlist ? MprisLoopState.Track : MprisLoopState.None;
            }
        }
    }

    RowLayout {
        Layout.fillWidth: true
        visible: mediaPanel.large
        Detail { Layout.fillWidth: false; text: qsTr("Player volume") }
        WidgetSlider {
            Layout.fillWidth: true
            to: 1
            sourceValue: mediaPanel.player?.volume ?? 0
            enabled: mediaPanel.player?.volumeSupported ?? false
            onMoved: mediaPanel.player.volume = value
        }
    }

    WidgetComboBox {
        openAbove: true
        Layout.fillWidth: true
        visible: mediaPanel.large
        enabled: mediaPanel.routes.outputs.length > 0 && !routeQuery.running
        model: [qsTr("Choose player output"), ...mediaPanel.routes.outputs.map(output => output.description)]
        currentIndex: mediaPanel.routes.outputs.findIndex(output => output.index === mediaPanel.routes.route) + 1
        onActivated: index => {
            if (index > 0 && mediaPanel.player)
                routeQuery.exec(mediaPanel.backendCommand("route", [mediaPanel.player.dbusName, mediaPanel.routes.outputs[index - 1].name]));
        }
    }
}
