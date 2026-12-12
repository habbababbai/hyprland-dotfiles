import QtQuick
import QtQuick.Controls

Slider {
    id: slider
    required property real sourceValue
    implicitHeight: 30
    implicitWidth: 150
    padding: 4
    live: true
    opacity: enabled ? 1 : 0.45

    // Hold the local position through the drag and late backend echoes.
    Binding {
        target: slider
        property: "value"
        value: slider.sourceValue
        when: !slider.pressed && !settle.running
        restoreMode: Binding.RestoreNone
    }
    Timer { id: settle; interval: 180 }
    onPressedChanged: if (!pressed) settle.restart()
    onMoved: settle.restart()

    background: Rectangle {
        x: slider.leftPadding
        y: (slider.height - height) / 2
        width: slider.availableWidth
        height: 5
        radius: 3
        color: Theme.border
        Rectangle {
            width: parent.width * slider.visualPosition
            height: parent.height
            radius: parent.radius
            color: Theme.blue
        }
    }
    handle: Rectangle {
        x: slider.leftPadding + slider.visualPosition * (slider.availableWidth - width)
        y: (slider.height - height) / 2
        implicitWidth: 15
        implicitHeight: 15
        radius: width / 2
        color: slider.pressed ? Theme.orange : slider.hovered || slider.visualFocus ? Theme.blue : Theme.text
        border.color: Theme.border
    }
}
