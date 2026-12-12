import QtQuick

Item {
    id: icon

    // These glyphs render one pixel below their measured center in FiraCode Nerd Font.
    readonly property int opticalOffset: ["", "", ""].includes(text) ? -1 : 0
    property alias color: glyph.color
    property alias text: glyph.text
    implicitWidth: Theme.barIconSize
    implicitHeight: Theme.barIconSize

    TextMetrics {
        id: metrics
        font: glyph.font
        text: glyph.text
    }

    BarGlyph {
        id: glyph

        x: Math.round((icon.width - metrics.tightBoundingRect.width) / 2 - metrics.tightBoundingRect.x)
        y: Math.round((icon.height - metrics.tightBoundingRect.height) / 2
                      - metrics.tightBoundingRect.y - baselineOffset) + icon.opticalOffset
        horizontalAlignment: Text.AlignLeft
        color: Theme.barStatusIcon
    }
}
