import QtQuick
import QtQuick.Controls

Button {
    font.family: Theme.fontFamily
    id: button

    property int labelSize: 13
    property bool leading: false
    property color ink: !enabled ? Theme.muted : down || checked ? Theme.orange : hovered ? Theme.blue : Theme.text

    implicitHeight: 28
    leftPadding: 8
    rightPadding: 8
    topPadding: 2
    bottomPadding: 2

    background: Rectangle {
        radius: 6
        color: button.down ? Theme.selection : button.hovered || button.checked ? "#21262d" : "transparent"
        border.width: button.visualFocus ? 2 : 0
        border.color: Theme.blue
    }

    contentItem: Text {
        text: button.text
        color: button.ink
        font.family: Theme.fontFamily
        font.pixelSize: button.labelSize
        horizontalAlignment: button.leading ? Text.AlignLeft : Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }
}
