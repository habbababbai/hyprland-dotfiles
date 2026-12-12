import QtQuick
import QtQuick.Controls

ComboBox {
    font.family: Theme.fontFamily
    id: control

    property bool openAbove: false

    implicitHeight: 28
    leftPadding: 8
    rightPadding: indicator.width + 12

    contentItem: Text {
        text: control.displayText
        color: control.enabled ? Theme.text : Theme.muted
        font.family: Theme.fontFamily
        font.pixelSize: 13
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }

    indicator: Text {
        font.family: Theme.fontFamily
        x: control.width - width - 8
        y: control.topPadding + (control.availableHeight - height) / 2
        text: "▾"
        color: control.enabled ? Theme.text : Theme.muted
        font.pixelSize: 12
    }

    background: Rectangle {
        radius: 6
        color: control.down ? Theme.selection : control.hovered ? "#21262d" : "#161b22"
        border.color: control.visualFocus ? Theme.blue : Theme.border
    }

    delegate: ItemDelegate {
        font.family: Theme.fontFamily
        id: option
        required property int index
        required property string modelData
        width: ListView.view?.width ?? control.width
        implicitHeight: 28
        highlighted: control.highlightedIndex === index
        leftPadding: 8
        rightPadding: 8

        contentItem: Text {
            text: option.modelData
            color: Theme.text
            font.family: Theme.fontFamily
            font.pixelSize: 13
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
            textFormat: Text.PlainText
        }
        background: Rectangle {
            radius: 5
            color: option.highlighted ? Theme.selection
                : option.hovered ? "#21262d" : "transparent"
        }
    }

    popup: Popup {
        y: control.openAbove ? -height - 4 : control.height + 4
        width: control.width
        implicitHeight: Math.min(control.count * 28, 196) + padding * 2
        padding: 3
        popupType: Popup.Item

        contentItem: ListView {
            clip: true
            model: control.popup.visible ? control.delegateModel : null
            currentIndex: control.highlightedIndex
            ScrollIndicator.vertical: ScrollIndicator {}
        }

        background: Rectangle {
            radius: 7
            color: Theme.base
            border.color: Theme.border
        }
    }
}
