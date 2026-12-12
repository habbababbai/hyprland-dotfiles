import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Quickshell
import Quickshell.Hyprland
import Quickshell.Services.Mpris
import Quickshell.Wayland

PanelWindow {
    id: bar

    required property string clockText
    required property BarStatus status
    property bool replacement: false
    property NotificationPreview notifications
    property string openPopup: ""
    readonly property HyprlandMonitor monitor: Hyprland.monitorFor(screen)
    readonly property HyprlandToplevel focusedWindow: {
        const active = ToplevelManager.activeToplevel;
        return (active && Hyprland.toplevels.values.find(window => window.wayland === active))
            || Hyprland.activeToplevel;
    }
    readonly property MprisPlayer spotify: Mpris.players.values.find(
        player => player.dbusName === "org.mpris.MediaPlayer2.spotify") ?? null
    readonly property var workspaces: Hyprland.workspaces.values.filter(
        workspace => bar.monitor && workspace.monitor === bar.monitor
                   && !workspace.name.startsWith("special:"))

    readonly property bool calendarVisible: calendar.backingWindowVisible
    readonly property int calendarWeeks: calendar.weekCount
    readonly property var statusWidgets: ({audio: audioWidget, wifi: wifiWidget, tray: trayWidget, window: windowActions, capture: captureWidget, launcher: launcherWidget, caffeine: caffeineWidget, display: displayWidget, system: ubuntuWidget, switcher: switcherWidget, spotify: spotifyWidget, clipboard: clipboardWidget, clearClipboard: clipboardWidget})

    function showPopup(name) {
        if (name === "clipboard" || name === "clearClipboard")
            clipboardWidget.confirmClear = name === "clearClipboard";
        openPopup = name;
    }

    function togglePopup(name) {
        if (openPopup === name)
            openPopup = "";
        else
            showPopup(name);
    }

    anchors {
        top: true
        left: true
        right: true
    }

    margins {
        top: replacement ? 8 : 44
        left: 12
        right: 12
    }

    implicitHeight: replacement ? 36 : 34
    exclusionMode: replacement ? ExclusionMode.Auto : ExclusionMode.Ignore
    mask: replacement ? null : previewMask
    Region {
        id: previewMask
        Region { item: systemButton }
        Region { item: workspaceList }
        Region { item: windowButton }
        Region { item: activeWindowButton.visible ? activeWindowButton : null }
        Region { item: mediaButton.visible ? mediaButton : null }
        Region { item: bell.visible ? bell : null }
        Region { item: clockButton }
        Region { item: statusControls }
    }
    color: "transparent"

    WlrLayershell.namespace: replacement ? "hd-bar" : "hyprland-desktop-preview"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None

    Rectangle {
        anchors.fill: parent
        color: bar.replacement ? Qt.alpha(Theme.base, 0.82) : Theme.base
        border.width: 1
        border.color: Qt.alpha(Theme.border, 0.94)
        radius: bar.replacement ? 14 : 8


        Rectangle {
            id: mediaButton
            visible: !!bar.spotify
            implicitWidth: Math.min(mediaLabel.implicitWidth + 16, bar.width / 4)
            implicitHeight: Theme.barControlHeight
            anchors.centerIn: parent
            width: implicitWidth
            height: implicitHeight
            radius: 5
            color: mediaMouse.containsMouse ? Theme.border : "transparent"
            Accessible.name: qsTr("Spotify controls")

            Text {
                font.family: Theme.fontFamily
                id: mediaLabel
                anchors.fill: parent
                anchors.leftMargin: 8
                anchors.rightMargin: 8
                verticalAlignment: Text.AlignVCenter
                text: bar.spotify
                    ? (bar.spotify.isPlaying ? "▶  " : "Ⅱ  ")
                        + [bar.spotify.trackArtist, bar.spotify.trackTitle].filter(Boolean).join(" · ")
                    : ""
                elide: Text.ElideRight
                color: bar.spotify?.isPlaying ? Theme.spotify : Theme.text
                font.pixelSize: 13
                textFormat: Text.PlainText
            }


            MouseArea {
                id: mediaMouse
                anchors.fill: parent
                acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: event => {
                    const player = bar.spotify;
                    if (!player)
                        return;
                    if (event.button === Qt.LeftButton) {
                        bar.togglePopup("spotify");
                    } else if (event.button === Qt.MiddleButton && player.canTogglePlaying) {
                        player.togglePlaying();
                    } else if (event.button === Qt.RightButton && player.canGoNext) {
                        player.next();
                    }
                }
                onWheel: event => {
                    if (event.angleDelta.y && bar.spotify?.canSeek)
                        bar.spotify.seek(event.angleDelta.y > 0 ? 10 : -10);
                }
            }
        }

        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 12
            anchors.rightMargin: 12
            spacing: 12

            Rectangle {
                id: systemButton
                implicitWidth: 34
                implicitHeight: Theme.barControlHeight
                radius: 5
                color: bar.openPopup === "system" ? Theme.selection
                       : systemMouse.containsMouse ? Theme.border : "transparent"

                Accessible.name: qsTr("Ubuntu system menu")

                Image {
                    anchors.centerIn: parent
                    width: Theme.barIconSize
                    height: Theme.barIconSize
                    source: "file://" + (Quickshell.env("XDG_CONFIG_HOME") || Quickshell.env("HOME") + "/.config") + "/hypr/desktop.svg"
                }

                MouseArea {
                    id: systemMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: bar.togglePopup("system")
                }
            }

            Button {
                font.family: Theme.fontFamily
                id: activeWindowButton
                topPadding: 0
                bottomPadding: 0
                visible: !!bar.focusedWindow
                Layout.preferredWidth: Math.min(implicitWidth, bar.width / 6)
                implicitHeight: Theme.barControlHeight
                text: bar.focusedWindow?.title ?? ""

                background: Rectangle {
                    radius: 5
                    color: activeWindowButton.hovered ? Theme.border : "transparent"
                }

                contentItem: RowLayout {
                    spacing: 5

                    Image {
                        readonly property string appId: bar.focusedWindow?.wayland?.appId
                            || bar.focusedWindow?.lastIpcObject?.class || ""
                        readonly property string iconName: appId
                            ? DesktopEntries.heuristicLookup(appId)?.icon || appId : ""
                        source: iconName.startsWith("/") ? "file://" + iconName
                            : iconName ? Quickshell.iconPath(iconName, true) : ""
                        Layout.preferredWidth: Theme.barIconSize
                        Layout.preferredHeight: Theme.barIconSize
                        sourceSize.width: 2 * Theme.barIconSize
                        sourceSize.height: 2 * Theme.barIconSize
                        fillMode: Image.PreserveAspectFit
                        mipmap: true
                        smooth: true
                        visible: status === Image.Ready
                    }

                    Text {
                        font.family: Theme.fontFamily
                        Layout.fillWidth: true
                        text: activeWindowButton.text
                        color: Theme.text
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                    }
                }

                MouseArea {
                    anchors.fill: parent
                    acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
                    cursorShape: Qt.PointingHandCursor
                    onClicked: event => {
                        if (event.button === Qt.LeftButton) {
                            bar.togglePopup("window");
                        } else if (event.button === Qt.MiddleButton) {
                            Hyprland.dispatch("killactive");
                        } else {
                            bar.togglePopup("switcher");
                        }
                    }
                }
            }

            Button {
                font.family: Theme.fontFamily
                id: windowButton
                topPadding: 0
                bottomPadding: 0
                implicitWidth: 34
                implicitHeight: Theme.barControlHeight
                text: ""
                Accessible.name: qsTr("Window switcher")
                background: Rectangle {
                    radius: 5
                    color: bar.openPopup === "switcher" ? Theme.selection
                        : windowButton.hovered ? Theme.border : "transparent"
                }
                contentItem: BarGlyph {
                    text: windowButton.text
                    color: Theme.blue
                }
                onClicked: bar.togglePopup("switcher")
            }

            ListView {
                id: workspaceList
                Layout.preferredWidth: Math.min(contentWidth, bar.width / 3)
                Layout.maximumWidth: Math.max(0, (bar.width - mediaButton.width) / 2
                    - systemButton.width - activeWindowButton.width - windowButton.width - 60)
                Layout.fillHeight: true
                model: bar.workspaces
                orientation: ListView.Horizontal
                spacing: 4
                interactive: contentWidth > width
                clip: true

                delegate: Item {
                    required property HyprlandWorkspace modelData
                    implicitWidth: workspaceItems.implicitWidth + 8
                    height: ListView.view.height

                    Rectangle {
                        anchors.fill: parent
                        anchors.topMargin: 5
                        anchors.bottomMargin: 5
                        radius: 6
                        color: modelData === bar.monitor?.activeWorkspace ? Theme.selection : "transparent"
                    }

                    Row {
                        id: workspaceItems
                        anchors.centerIn: parent
                        spacing: 2

                        Rectangle {
                            width: Math.max(18, workspaceLabel.implicitWidth + 8)
                            height: Theme.barControlHeight
                            radius: 4
                            color: workspaceButton.containsMouse ? Theme.border : "transparent"

                            Text {
                                font.family: Theme.fontFamily
                                id: workspaceLabel
                                anchors.centerIn: parent
                                text: modelData.name
                                color: modelData.urgent ? Theme.orange
                                       : modelData === bar.monitor?.activeWorkspace
                                         ? Theme.blue : Theme.muted
                                font.pixelSize: 13
                                textFormat: Text.PlainText
                            }

                            MouseArea {
                                id: workspaceButton
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    bar.openPopup = "";
                                    modelData.activate();
                                }
                            }
                        }

                        Repeater {
                            model: modelData.toplevels.values.slice().sort((left, right) => {
                                const a = left.lastIpcObject.at;
                                const b = right.lastIpcObject.at;
                                const missing = Number(!a) - Number(!b);
                                return missing || (a && b ? a[0] - b[0] || a[1] - b[1] : 0);
                            })

                            delegate: Rectangle {
                                required property HyprlandToplevel modelData
                                readonly property string appId: modelData.wayland?.appId
                                                                 || modelData.lastIpcObject.class || ""
                                readonly property string iconName: appId
                                    ? DesktopEntries.heuristicLookup(appId)?.icon || appId : ""
                                readonly property string iconSource: iconName.startsWith("/")
                                    ? Qt.resolvedUrl(iconName).toString()
                                    : iconName ? Quickshell.iconPath(iconName, true) : ""
                                width: Theme.barIconSize + 6
                                height: Theme.barControlHeight
                                radius: 4
                                color: modelData === bar.focusedWindow ? Theme.blue
                                       : appMouse.containsMouse ? Theme.border : "transparent"

                                Image {
                                    id: appIcon
                                    anchors.centerIn: parent
                                    width: Theme.barIconSize
                                    height: Theme.barIconSize
                                    sourceSize.width: 2 * Theme.barIconSize
                                    sourceSize.height: 2 * Theme.barIconSize
                                    fillMode: Image.PreserveAspectFit
                                    mipmap: true
                                    smooth: true
                                    source: iconSource
                                    visible: status === Image.Ready
                                }

                                Text {
                                    font.family: Theme.fontFamily
                                    anchors.centerIn: parent
                                    visible: appIcon?.status !== Image.Ready
                                    text: appId.slice(0, 1).toLocaleUpperCase() || "•"
                                    color: modelData === bar.focusedWindow ? Theme.base : Theme.text
                                    font.pixelSize: 12
                                    textFormat: Text.PlainText
                                }

                                MouseArea {
                                    id: appMouse
                                    anchors.fill: parent
                                    enabled: !!modelData.address && modelData.address !== "0"
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: {
                                        bar.openPopup = "";
                                        Hyprland.dispatch("focuswindow address:0x" + modelData.address);
                                    }
                                }
                            }
                        }
                    }
                }
            }

            Item { Layout.fillWidth: true }

            RowLayout {
                Layout.alignment: Qt.AlignVCenter
                spacing: 2

                StatusControls {
                    id: statusControls
                    status: bar.status
                    onOpenWidget: widget => bar.togglePopup(widget)
                }

                Button {
                    font.family: Theme.fontFamily
                    id: bell
                    topPadding: 0
                    bottomPadding: 0
                    visible: !!bar.notifications
                    implicitWidth: Theme.barIconSize + 12
                    implicitHeight: Theme.barControlHeight
                    readonly property bool dnd: bar.notifications?.dnd ?? false
                    Accessible.name: dnd ? qsTr("Notification history, do not disturb on")
                                         : qsTr("Notification history")
                    onClicked: bar.openPopup = bar.openPopup === "notifications" ? "" : "notifications"

                    TapHandler {
                        acceptedButtons: Qt.RightButton
                        onTapped: {
                            if (bar.notifications)
                                bar.notifications.dnd = !bar.notifications.dnd;
                        }
                    }

                    background: Rectangle {
                        radius: 5
                        color: bar.openPopup === "notifications" ? Theme.selection
                            : bell.hovered ? Theme.border : "transparent"
                    }

                    contentItem: Item {
                        BarStatusGlyph {
                            anchors.centerIn: parent
                            width: implicitWidth
                            height: implicitHeight
                            color: bell.dnd || (bar.notifications?.unread ?? 0) > 0 || bar.openPopup === "notifications"
                                ? Theme.orange : Theme.barStatusIcon
                            text: bell.dnd ? "" : ""
                        }
                    }

                    Rectangle {
                        anchors.top: parent.top
                        anchors.right: parent.right
                        anchors.topMargin: 4
                        anchors.rightMargin: 4
                        width: 5
                        height: 5
                        radius: 4
                        color: Theme.orange
                        visible: (bar.notifications?.unread ?? 0) > 0
                    }
                }

                Rectangle {
                    id: clockButton
                    implicitWidth: clockLabel.implicitWidth + 16
                    implicitHeight: Theme.barControlHeight
                    radius: 5
                    color: bar.openPopup === "calendar" ? Theme.selection
                           : clockMouse.containsMouse ? Theme.border : "transparent"

                    Text {
                        font.family: Theme.fontFamily
                        id: clockLabel
                        anchors.centerIn: parent
                        text: bar.clockText
                        color: Theme.text
                        font.pixelSize: 13
                        textFormat: Text.PlainText
                    }

                    MouseArea {
                        id: clockMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: bar.openPopup = bar.openPopup === "calendar" ? "" : "calendar"
                    }
                }
            }
        }
    }

    ClipboardPopup {
        id: clipboardWidget
        screen: bar.screen
        visible: bar.openPopup === "clipboard" || bar.openPopup === "clearClipboard"
        onDismissed: if (visible) bar.openPopup = ""
    }

    SpotifyPopup {
        screen: bar.screen
        barInset: bar.margins.left
        barBottom: bar.margins.top + bar.height
        id: spotifyWidget
        anchorItem: mediaButton
        player: bar.spotify
        visible: bar.openPopup === "spotify" && mediaButton.visible
        onDismissed: if (bar.openPopup === "spotify") bar.openPopup = ""
    }

    CaffeinePopup {
        screen: bar.screen
        barInset: bar.margins.left
        barBottom: bar.margins.top + bar.height
        id: caffeineWidget
        anchorItem: statusControls.caffeineAnchor
        status: bar.status
        visible: bar.openPopup === "caffeine"
        onDismissed: if (bar.openPopup === "caffeine") bar.openPopup = ""
    }

    DisplayModePopup {
        id: displayWidget
        screen: bar.screen
        status: bar.status
        visible: bar.openPopup === "display" && !!bar.status.displayPrompt
        onDismissed: bar.status.answerDisplay("")
    }

    CapturePopup {
        id: captureWidget
        screen: bar.screen
        status: bar.status
        visible: bar.openPopup === "capture"
        onDismissed: if (bar.openPopup === "capture") bar.openPopup = ""
    }

    LauncherPopup {
        id: launcherWidget
        screen: bar.screen
        visible: bar.openPopup === "launcher"
        onDismissed: if (bar.openPopup === "launcher") bar.openPopup = ""
    }

    WindowActionsPopup {
        screen: bar.screen
        barInset: bar.margins.left
        barBottom: bar.margins.top + bar.height
        id: windowActions
        anchorItem: activeWindowButton
        focusedWindow: bar.focusedWindow
        visible: bar.openPopup === "window" && activeWindowButton.visible
        onDismissed: if (bar.openPopup === "window") bar.openPopup = ""
    }

    TrayPopup {
        screen: bar.screen
        barInset: bar.margins.left
        barBottom: bar.margins.top + bar.height
        id: trayWidget
        anchorItem: statusControls.trayAnchor
        visible: bar.openPopup === "tray"
        onDismissed: if (bar.openPopup === "tray") bar.openPopup = ""
    }

    AudioPopup {
        screen: bar.screen
        barInset: bar.margins.left
        barBottom: bar.margins.top + bar.height
        id: audioWidget
        anchorItem: statusControls.audioAnchor
        visible: bar.openPopup === "audio" && statusControls.audioAnchor.visible
        onDismissed: if (bar.openPopup === "audio") bar.openPopup = ""
    }

    WifiPopup {
        screen: bar.screen
        barInset: bar.margins.left
        barBottom: bar.margins.top + bar.height
        id: wifiWidget
        anchorItem: statusControls.wifiAnchor
        status: bar.status
        visible: bar.openPopup === "wifi"
        onDismissed: if (bar.openPopup === "wifi") bar.openPopup = ""
    }

    NotificationPopup {
        anchorItem: bell
        state: bar.notifications
        visible: bell.visible && bar.openPopup === "notifications"
        onDismissed: {
            if (bar.openPopup === "notifications")
                bar.openPopup = "";
        }
    }

    WindowPicker {
        id: switcherWidget
        screen: bar.screen
        focusedWindow: bar.focusedWindow
        visible: bar.openPopup === "switcher"
        onDismissed: if (bar.openPopup === "switcher") bar.openPopup = ""
    }

    CalendarPopup {
        screen: bar.screen
        barInset: bar.margins.left
        barBottom: bar.margins.top + bar.height
        id: calendar
        anchorItem: clockButton
        visible: bar.openPopup === "calendar"
        onDismissed: {
            if (bar.openPopup === "calendar")
                bar.openPopup = "";
        }
    }

    UbuntuPopup {
        screen: bar.screen
        barInset: bar.margins.left
        barBottom: bar.margins.top + bar.height
        id: ubuntuWidget
        anchorItem: systemButton
        visible: bar.openPopup === "system"
        onDismissed: {
            if (bar.openPopup === "system")
                bar.openPopup = "";
        }
    }
}
