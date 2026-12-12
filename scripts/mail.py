#!/usr/bin/env python3
import json
import subprocess


def read(*command):
    return subprocess.check_output(command, text=True)


def run(*command):
    subprocess.run(command, check=True)


def clients():
    return [client for client in json.loads(read("hyprctl", "-j", "clients")) if client["mapped"]]


def focus(client):
    run("hyprctl", "dispatch", "focuswindow", f'address:{client["address"]}')


def mail():
    for client in clients():
        if client["class"].lower() in {"thunderbird", "org.mozilla.thunderbird"}:
            focus(client)
            return
    run("hyprctl", "dispatch", "workspace", "name:mail")
    subprocess.Popen(["thunderbird"], start_new_session=True)


if __name__ == "__main__":
    mail()
