import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Pipewire
import Quickshell.Services.UPower
import Quickshell.Services.SystemTray

Scope {
    id: status

    readonly property string widgets: Quickshell.shellPath("../../../../widgets-gtk/")
    readonly property string setup: Quickshell.shellPath("../../../../scripts/")
    readonly property string nightLight: setup + "night-light.py"
    readonly property var audio: Pipewire.defaultAudioSink?.audio ?? null
    readonly property var battery: UPower.displayDevice
    readonly property var capture: captureStatus.result
    readonly property var notifications: notificationStatus.result
    readonly property var night: nightStatus.result
    // The preview leaves the existing Waybar tray host in charge.
    readonly property int trayCount: Quickshell.env("QS_DESKTOP_BAR") === "1"
        ? SystemTray.items.values.length : -1
    property string wifi: ""

    property alias caffeineDuration: caffeineState.duration
    property alias caffeineDeadline: caffeineState.deadline
    property double currentTime: Date.now()
    property string caffeineError: ""
    readonly property string caffeineDescription: {
        if (caffeineDuration === 0)
            return qsTr("Idle locking follows your settings");
        if (caffeineDuration < 0)
            return qsTr("Staying awake until turned off");
        const remaining = Math.max(0, Math.ceil((caffeineDeadline - currentTime) / 1000));
        return qsTr("Staying awake · %1:%2 left")
            .arg(Math.floor(remaining / 60)).arg(String(remaining % 60).padStart(2, "0"));
    }

    property var displayPrompt: null
    property double displayDeadline: 0
    readonly property int displaySeconds: Math.max(0, Math.ceil((displayDeadline - currentTime) / 1000))
    signal displayPromptReady()
    signal displayPromptClosed()

    PersistentProperties {
        id: caffeineState
        reloadableId: "caffeineState"

        property int duration: 0
        property double deadline: 0

        onLoaded: {
            if (duration > 0 && deadline <= Date.now()) {
                status.setCaffeine(0);
            } else if (duration !== 0) {
                idleHold.running = true;
            }
        }
    }

    function setCaffeine(duration) {
        caffeineError = "";
        caffeineDuration = duration;
        currentTime = Date.now();
        caffeineDeadline = duration > 0 ? currentTime + duration * 1000 : 0;
        idleHold.running = duration !== 0;
    }

    function startDisplay() {
        if (!displayWorker.running)
            displayWorker.running = true;
    }

    function answerDisplay(answer) {
        if (!displayPrompt)
            return;
        displayPrompt = null;
        displayPromptClosed();
        displayWorker.write(answer + "\n");
    }

    Process {
        id: idleHold
        command: ["systemd-inhibit", "--what=idle", "--mode=block", "--who=Caffeinate",
                  "--why=Prevent automatic idle locking", "sleep", "infinity"]
        onExited: exitCode => {
            if (status.caffeineDuration !== 0) {
                status.caffeineDuration = 0;
                status.caffeineError = qsTr("Could not keep the session awake.");
            }
        }
    }

    Timer {
        interval: 250
        repeat: true
        running: status.caffeineDuration > 0 || status.displayDeadline > 0 && !!status.displayPrompt
        onTriggered: {
            status.currentTime = Date.now();
            if (status.caffeineDuration > 0 && status.currentTime >= status.caffeineDeadline)
                status.setCaffeine(0);
        }
    }

    Process {
        id: displayWorker
        stdinEnabled: true
        command: ["python3", "-B", status.widgets + "display_mode_worker.py"]
        stdout: SplitParser {
            onRead: line => {
                try {
                    const prompt = JSON.parse(line);
                    if (!Array.isArray(prompt.choices))
                        return;
                    status.currentTime = Date.now();
                    status.displayDeadline = prompt.timeout ? status.currentTime + 1000 * prompt.timeout : 0;
                    status.displayPrompt = prompt;
                    status.displayPromptReady();
                } catch (error) {
                    console.warn("Display mode worker sent an invalid prompt");
                }
            }
        }
        onExited: {
            status.displayPrompt = null;
            status.displayDeadline = 0;
            status.displayPromptClosed();
        }
    }

    function launch(command, fallback) {
        Quickshell.execDetached({
            command: fallback
                ? ["sh", "-c", 'runner=$1; script=$2; arg=$3; shift 3; "$@" && exit 0; if [ -n "$arg" ]; then exec "$runner" "$script" "$arg"; else exec "$runner" "$script"; fi',
                   "bar-action", fallback[2] ?? "python3", fallback[0], fallback[1] ?? "", ...command]
                : command
        });
    }

    PwObjectTracker {
        objects: Pipewire.defaultAudioSink ? [Pipewire.defaultAudioSink] : []
    }

    component JsonStatus: Process {
        id: query
        property int interval: 2000
        property var result: ({})
        stdout: StdioCollector {
            onStreamFinished: {
                try {
                    query.result = JSON.parse(text);
                } catch (error) {
                    query.result = {};
                }
            }
        }
        property Timer refresh: Timer {
            interval: query.interval
            running: true
            repeat: true
            triggeredOnStart: true
            onTriggered: query.running = true
        }
    }

    JsonStatus {
        id: captureStatus
        command: ["python3", "-B", status.setup + "capture.py", "status"]
    }
    JsonStatus {
        id: notificationStatus
        command: ["python3", "-B", status.widgets + "notification_badge.py"]
    }
    JsonStatus {
        id: nightStatus
        interval: 10000
        command: [status.nightLight, "status"]
    }

    Process {
        id: wifiStatus
        command: ["nmcli", "-t", "--escape", "no", "-f", "ACTIVE,SSID,SIGNAL", "device", "wifi", "list", "--rescan", "no"]
        stdout: StdioCollector {
            onStreamFinished: {
                const active = text.split("\n").find(line => line.startsWith("yes:"));
                status.wifi = active ? active.slice(4).replace(/:(\d+)$/, " · $1%") : "";
            }
        }
        property Timer refresh: Timer {
            interval: 5000
            running: true
            repeat: true
            triggeredOnStart: true
            onTriggered: wifiStatus.running = true
        }
    }
}
