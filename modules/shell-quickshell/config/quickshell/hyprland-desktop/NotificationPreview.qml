import QtQuick
import Quickshell
import Quickshell.Services.Notifications

Scope {
    id: server

    property bool dnd: false
    property bool grouped: true
    property int unread: 0
    property var history: []
    property var toasts: []
    property double now: Date.now()

    function remove(id) {
        history = history.filter(entry => entry.notice.id !== id);
        hideToast(id);
        unread = Math.min(unread, history.length);
    }

    function hideToast(id) {
        toasts = toasts.filter(entry => entry.notice.id !== id);
    }

    function clear() {
        for (const entry of history.slice())
            entry.notice.dismiss();
    }

    onDndChanged: {
        if (dnd)
            toasts = [];
    }

    NotificationServer {
        keepOnReload: false
        persistenceSupported: true
        bodyMarkupSupported: false
        actionsSupported: true
        imageSupported: true

        onNotification: notice => {
            notice.tracked = true;
            const id = notice.id;
            const entry = { notice: notice, received: Date.now() };
            notice.closed.connect(() => server.remove(id));
            if (server.history.length >= 40)
                server.history[server.history.length - 1].notice.dismiss();
            server.history = [entry].concat(server.history);
            server.unread++;
            if (!server.dnd)
                server.toasts = [entry].concat(server.toasts);
        }

    }

    Timer {
        interval: 250
        running: server.history.length > 0
        repeat: true
        onTriggered: {
            server.now = Date.now();
            const remaining = server.toasts.filter(entry =>
                entry.notice.urgency === NotificationUrgency.Critical
                || server.now - entry.received < 5000);
            if (remaining.length !== server.toasts.length)
                server.toasts = remaining;
        }
    }
}
