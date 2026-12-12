import QtQuick
import Quickshell
import Quickshell.Hyprland

PopupWindow {
    id: popup

    required property Item anchorItem
    required property Item focusItem
    signal dismissed()

    visible: false
    color: "transparent"

    anchor {
        item: popup.anchorItem
        edges: Edges.Bottom | Edges.Right
        gravity: Edges.Bottom | Edges.Left
        margins.bottom: -4
        adjustment: PopupAdjustment.FlipY | PopupAdjustment.Slide
    }

    onBackingWindowVisibleChanged: {
        if (backingWindowVisible) {
            // The Wayland popup surface is created after the visibility signal.
            Qt.callLater(() => {
                if (popup.backingWindowVisible) {
                    focusGrab.active = true;
                    popup.focusItem.forceActiveFocus();
                }
            });
        } else {
            focusGrab.active = false;
        }
    }

    HyprlandFocusGrab {
        id: focusGrab
        windows: [popup]

        onCleared: {
            if (popup.visible)
                popup.dismissed();
        }
    }

}
