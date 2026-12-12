import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Services.Pipewire

WidgetPopup {
    id: popup
    readonly property var audio: Pipewire.defaultAudioSink?.audio ?? null
    readonly property var outputs: Pipewire.nodes.values.filter(node => node.isSink && !node.isStream && node.audio)

    title: qsTr("Audio")
    implicitWidth: 342

    RowLayout {
        Layout.fillWidth: true
        spacing: 8

        WidgetButton {
            text: popup.audio?.muted ? "" : ""
            enabled: !!popup.audio
            ink: popup.audio?.muted ? Theme.orange : Theme.blue
            Accessible.name: qsTr("Mute or unmute audio")
            onClicked: popup.audio.muted = !popup.audio.muted
        }

        WidgetSlider {
            id: volume
            Layout.fillWidth: true
            enabled: !!popup.audio
            from: 0
            to: 1
            stepSize: 0.01
            sourceValue: Math.min(1, popup.audio?.volume ?? 0)
            onMoved: {
                if (popup.audio)
                    popup.audio.volume = value;
            }
            Accessible.name: qsTr("Volume")
        }

        Text {
            text: Math.round((volume.pressed ? volume.value : (popup.audio?.volume ?? 0)) * 100) + "%"
            Layout.minimumWidth: 40
            color: volume.pressed ? Theme.orange : Theme.blue
            font.family: Theme.fontFamily
            font.pixelSize: 12
        }
    }

    Text {
        text: qsTr("Output")
        color: Theme.blue
        font.family: Theme.fontFamily
        font.bold: true
    }

    ListView {
        id: outputs
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(outputs.count * 28, 220)
        model: popup.outputs
        clip: true
        ScrollBar.vertical: ScrollBar {}

        delegate: WidgetButton {
            required property var modelData
            width: ListView.view.width
            leading: true
            ink: modelData === Pipewire.defaultAudioSink ? Theme.blue : Theme.text
            text: (modelData.description || modelData.nickname || modelData.name)
                + (modelData === Pipewire.defaultAudioSink ? "  ✓" : "")
            onClicked: Pipewire.preferredDefaultAudioSink = modelData
        }
    }

    Text {
        font.family: Theme.fontFamily
        visible: outputs.count === 0
        text: qsTr("No audio outputs")
        color: Theme.muted
    }

    WidgetButton {
        Layout.fillWidth: true
        text: qsTr("Open sound mixer")
        onClicked: {
            popup.dismissed();
            Quickshell.execDetached({command: ["pavucontrol", "--tab=3"]});
        }
    }
}
