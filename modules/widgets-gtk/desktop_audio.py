"""PipeWire desktop output controls through its PulseAudio interface."""

from dataclasses import dataclass
import json
import subprocess


def command(*args):
    return subprocess.check_output(args, text=True, timeout=1.5).strip()


@dataclass(frozen=True)
class Output:
    index: int
    name: str
    description: str
    volume: int
    muted: bool


def outputs():
    values = json.loads(command("pactl", "--format=json", "list", "sinks"))
    result = []
    for sink in values:
        channels = [item["value"] for item in sink.get("volume", {}).values()]
        volume = round(sum(channels) / (len(channels) * 655.36)) if channels else 0
        result.append(Output(sink["index"], sink["name"], sink["description"], volume, sink["mute"]))
    return tuple(result)


def snapshot():
    return command("pactl", "get-default-sink"), outputs()


def volume(percent):
    command("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{percent}%")


def mute():
    command("pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle")


def select(name):
    command("pactl", "set-default-sink", name)
