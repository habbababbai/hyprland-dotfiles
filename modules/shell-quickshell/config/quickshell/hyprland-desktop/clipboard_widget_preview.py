"""Produce a bounded local preview of a cliphist entry."""

import base64
import json
import subprocess
import sys


def preview(entry):
    if not entry.isascii() or not entry.isdigit():
        return {}
    with subprocess.Popen(["cliphist", "decode"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        proc.stdin.write((entry + "\n").encode())
        proc.stdin.close()
        data = proc.stdout.read(2_000_001)
        if len(data) > 2_000_000:
            proc.kill()
            return {"text": "Entry is too large to preview."}
        if proc.wait():
            return {}
    mime = ("image/png" if data.startswith(b"\x89PNG\r\n\x1a\n")
            else "image/jpeg" if data.startswith(b"\xff\xd8") else "")
    if mime:
        return {"image": "data:" + mime + ";base64," + base64.b64encode(data).decode("ascii")}
    return {"text": data[:12000].decode("utf-8", errors="replace")}


if __name__ == "__main__":
    print(json.dumps(preview(sys.argv[1])))
