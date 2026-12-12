import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Wayland

Scope {
    id: desktop

    property NotificationPreview notifications
    property alias status: barStatus

    function panelForOutput(output) {
        const name = output || Hyprland.focusedMonitor?.name;
        return panels.instances.find(panel => panel.screen?.name === name)
            ?? (output ? null : panels.instances[0]);
    }

    function panelWithPopup(popup) {
        return panels.instances.find(panel => panel.openPopup === popup);
    }

    property string displayOutput: ""

    function startDisplay(output) {
        displayOutput = output;
        barStatus.startDisplay();
    }

    function cancelDisplay() {
        barStatus.answerDisplay("");
    }

    BarStatus {
        id: barStatus

        onDisplayPromptReady: {
            const panel = desktop.panelForOutput(displayPrompt.deadline === null ? desktop.displayOutput : "")
                ?? desktop.panelForOutput("");
            if (panel)
                panel.openPopup = "display";
            else
                answerDisplay("");
        }

        onDisplayPromptClosed: {
            const panel = desktop.panelWithPopup("display");
            if (panel)
                panel.openPopup = "";
        }
    }

    function dismissWidgets() {
        if (barStatus.displayPrompt)
            cancelDisplay();
        for (const panel of panels.instances) {
            if (panel.openPopup)
                panel.openPopup = "";
        }
    }

    readonly property bool widgetOpen: panels.instances.some(panel =>
        panel.openPopup && panel.openPopup !== "notifications")

    Variants {
        model: Quickshell.screens

        PanelWindow {
            required property ShellScreen modelData
            screen: modelData
            visible: desktop.widgetOpen
            color: "#01000000"
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "hd-widget-dismiss"
            WlrLayershell.layer: WlrLayer.Top
            WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

            anchors {
                top: true
                right: true
                bottom: true
                left: true
            }

            MouseArea {
                anchors.fill: parent
                acceptedButtons: Qt.AllButtons
                onPressed: desktop.dismissWidgets()
            }
        }
    }

    GlobalShortcut {
        appid: "quickshell"
        name: "dismiss-widget"
        description: qsTr("Dismiss an open desktop widget")

        onPressed: desktop.dismissWidgets()
    }

    LazyLoader {
        active: !!desktop.notifications && Quickshell.screens.length > 0
        component: NotificationToasts {
            state: desktop.notifications
            screen: Quickshell.screens.find(output => Hyprland.monitorFor(output) === Hyprland.focusedMonitor)
                ?? Quickshell.screens[0]
        }
    }

    // Same-workspace rearrangements can update geometry without moving a window to another workspace.
    Timer {
        interval: 500
        repeat: true
        running: true
        triggeredOnStart: true
        onTriggered: Hyprland.refreshToplevels()
    }

    SystemClock {
        id: clock
        precision: SystemClock.Minutes
    }

    Variants {
        id: panels
        model: Quickshell.screens

        PreviewBar {
            required property ShellScreen modelData
            screen: modelData
            status: barStatus
            replacement: Quickshell.env("QS_DESKTOP_BAR") === "1"
            notifications: desktop.notifications
            clockText: Qt.formatDateTime(clock.date, "ddd d MMM  HH:mm")
        }
    }
}
