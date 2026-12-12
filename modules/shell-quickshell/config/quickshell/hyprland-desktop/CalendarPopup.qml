import QtQuick
import QtQuick.Layouts

WidgetPopup {
    id: popup

    readonly property int dayMs: 86400000
    property date today: new Date()
    property date displayedMonth: new Date(today.getFullYear(), today.getMonth(), 1)
    readonly property date firstMonday: {
        const first = Date.UTC(displayedMonth.getFullYear(), displayedMonth.getMonth(), 1);
        return new Date(first - (new Date(first).getUTCDay() + 6) % 7 * dayMs);
    }
    readonly property int weekCount: {
        const year = displayedMonth.getFullYear();
        const month = displayedMonth.getMonth();
        const leadingDays = (new Date(year, month, 1).getDay() + 6) % 7;
        return Math.ceil((leadingDays + new Date(year, month + 1, 0).getDate()) / 7);
    }

    title: qsTr("Calendar")
    implicitWidth: 342

    headerAction: WidgetButton {
        text: qsTr("Today")
        onClicked: popup.resetMonth()
    }

    onVisibleChanged: if (visible) resetMonth()

    function resetMonth() {
        today = new Date();
        displayedMonth = new Date(today.getFullYear(), today.getMonth(), 1);
    }

    function changeMonth(offset) {
        const month = new Date(displayedMonth.getFullYear(), displayedMonth.getMonth() + offset, 1);
        if (month.getFullYear() >= 2 && month.getFullYear() <= 9998)
            displayedMonth = month;
    }

    function dateAt(index) {
        return new Date(firstMonday.getTime() + index * dayMs);
    }

    function isoWeek(monday) {
        const thursday = new Date(monday.getTime() + 3 * dayMs);
        const yearStart = Date.UTC(thursday.getUTCFullYear(), 0, 1);
        return 1 + Math.floor((thursday.getTime() - yearStart) / (7 * dayMs));
    }

    RowLayout {
        Layout.fillWidth: true
        spacing: 4

        WidgetButton {
            text: "‹"
            Accessible.name: qsTr("Previous month")
            onClicked: popup.changeMonth(-1)
        }
        Text {
            Layout.fillWidth: true
            Layout.leftMargin: 7
            text: Qt.formatDate(popup.displayedMonth, "MMMM yyyy")
            color: Theme.blue
            font.family: Theme.fontFamily
            font.bold: true
            font.pixelSize: 13
            textFormat: Text.PlainText
        }
        WidgetButton {
            text: "›"
            Accessible.name: qsTr("Next month")
            onClicked: popup.changeMonth(1)
        }
    }

    GridLayout {
        Layout.fillWidth: true
        columns: 8
        rowSpacing: 3
        columnSpacing: 2

        Repeater {
            model: 8
            Text {
                required property int index
                Layout.fillWidth: true
                Layout.preferredWidth: 32
                Layout.preferredHeight: 27
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                text: index === 0 ? qsTr("Wk") : Qt.formatDate(new Date(2024, 0, index), "ddd")
                color: Theme.muted
                font.family: Theme.fontFamily
                font.pixelSize: 11
                textFormat: Text.PlainText
            }
        }

        Repeater {
            model: popup.weekCount * 8

            Rectangle {
                id: cell
                required property int index
                readonly property bool weekColumn: index % 8 === 0
                readonly property date day: popup.dateAt(Math.floor(index / 8) * 7 + Math.max(0, index % 8 - 1))
                readonly property bool selected: !weekColumn
                    && day.getUTCFullYear() === popup.today.getFullYear()
                    && day.getUTCMonth() === popup.today.getMonth()
                    && day.getUTCDate() === popup.today.getDate()

                Layout.fillWidth: true
                Layout.preferredWidth: 32
                Layout.preferredHeight: 27
                radius: 6
                color: selected ? Qt.alpha(Theme.blue, 0.26) : "transparent"
                border.width: selected ? 1 : 0
                border.color: Qt.alpha(Theme.blue, 0.68)

                Text {
                    anchors.centerIn: parent
                    text: cell.weekColumn ? popup.isoWeek(cell.day) : cell.day.getUTCDate()
                    color: cell.weekColumn ? Theme.blue : cell.day.getUTCMonth() === popup.displayedMonth.getMonth()
                        ? Theme.text : Theme.muted
                    font.family: Theme.fontFamily
                    font.bold: cell.selected
                    font.pixelSize: cell.weekColumn ? 11 : 13
                    textFormat: Text.PlainText
                }
            }
        }
    }
}
