"""Read and activate windows through Hyprland's existing IPC."""

from dataclasses import dataclass
import json
import re
import subprocess


@dataclass(frozen=True)
class Window:
    address: str
    pid: int
    app: str
    initial_app: str
    title: str
    monitor_id: int
    output: str
    workspace_id: int
    workspace: str
    active: bool = False
    focus_history: int | None = None

    @property
    def location(self):
        return f"{self.output} · Workspace {self.workspace}"

    def matches_query(self, query):
        searchable = f"{self.title} {self.app} {self.initial_app} {self.location}".casefold()
        return all(token in searchable for token in query.casefold().split())


def read(command):
    result = subprocess.run(
        ("hyprctl", "-j", command), capture_output=True, text=True, check=True, timeout=1,
    )
    return json.loads(result.stdout)


def valid_client(client):
    return client.get("mapped") is True and re.fullmatch(r"0x[0-9a-fA-F]+", client.get("address", ""))


def snapshot():
    monitors = {monitor["id"]: monitor["name"] for monitor in read("monitors")}
    active = read("activewindow").get("address")
    entries = []
    for client in read("clients"):
        if not valid_client(client):
            continue
        monitor = client["monitor"]
        workspace = client["workspace"]
        entries.append(Window(
            address=client["address"],
            pid=client["pid"],
            app=client.get("class") or client.get("initialClass") or "Application",
            initial_app=client.get("initialClass") or "",
            title=client.get("title") or "",
            monitor_id=monitor,
            output=monitors.get(monitor, "Other windows"),
            workspace_id=workspace["id"],
            workspace=workspace.get("name") or str(workspace["id"]),
            active=client["address"] == active,
            focus_history=client.get("focusHistoryID"),
        ))
    return sorted(entries, key=lambda window: (window.monitor_id, window.workspace_id, window.app.casefold()))


def recent_apps(entries):
    def rank(window):
        recent = window.focus_history
        return not window.active, recent if recent is not None and recent >= 0 else float("inf")

    apps = {}
    for window in sorted(entries, key=rank):
        identity = window.initial_app or window.app
        key = window.address if identity == "Application" else identity.casefold()
        apps.setdefault(key, window)
    return list(apps.values())


def is_current(window):
    return any(
        valid_client(client)
        and client["address"] == window.address
        and client["pid"] == window.pid
        and (client.get("initialClass") or "") == window.initial_app
        for client in read("clients")
    )


def focus(window):
    if not is_current(window):
        return False
    result = subprocess.run(
        ("hyprctl", "dispatch", "focuswindow", f"address:{window.address}"),
        capture_output=True, text=True, check=True, timeout=1,
    )
    return result.stdout.strip() == "ok"
