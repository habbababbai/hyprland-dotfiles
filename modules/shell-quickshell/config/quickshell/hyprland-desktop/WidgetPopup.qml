import QtQuick

CenteredWidget {
    id: popup

    required property Item anchorItem
    property bool alignLeft: false
    property int barInset: 0
    property int barBottom: 36

    anchors {
        top: true
        left: true
    }

    margins {
        top: popup.barBottom + 8
        left: {
            const center = popup.anchorItem.mapToItem(null, popup.anchorItem.width / 2, 0).x + popup.barInset;
            const requested = popup.alignLeft ? 12 : center - popup.implicitWidth / 2;
            return Math.max(12, Math.min(requested, (popup.screen?.width ?? popup.implicitWidth + 24)
                - popup.implicitWidth - 12));
        }
    }
}
