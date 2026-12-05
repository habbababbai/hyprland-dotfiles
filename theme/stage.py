#!/usr/bin/env python3
"""Stage the GitHub Dark colors over this PC's Dusk configuration."""

import argparse
from pathlib import Path
import re
import shutil
import tomllib


THEME = Path(__file__).with_name("github-dark.toml")
CSS_ROLES = {
    "111827": "base",
    "d9d0bf": "text",
    "354967": "selection",
    "89add7": "blue",
    "a3acbd": "muted",
    "dcb0c7": "pink",
    "b9afe0": "purple",
    "a8c9ae": "green",
    "d5c6a2": "yellow",
    "ddb984": "yellow",
    "e38c7c": "red",
    "a6cba1": "green",
}


def css_colors(stylesheet):
    palette_import = '@import url("github-dark.css");'
    if stylesheet.startswith(palette_import):
        return stylesheet
    def solid(match):
        role = CSS_ROLES.get(match[1].lower())
        return f"@gh_{role}" if role else match[0]

    def translucent(match):
        color = "".join(f"{int(channel):02x}" for channel in match.groups()[:3])
        role = CSS_ROLES.get(color)
        return f"alpha(@gh_{role}, {match[4]})" if role else match[0]

    stylesheet = re.sub(r"#([0-9a-fA-F]{6})\b", solid, stylesheet)
    stylesheet = re.sub(
        r"rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*([\d.]+)\s*\)",
        translucent,
        stylesheet,
    )
    return f"{palette_import}\n\n" + stylesheet


def replace_hex(text, replacements, palette):
    pattern = "|".join(replacements)
    return re.sub(
        pattern, lambda match: palette[replacements[match[0]]], text
    )


def stage(source, destination):
    with THEME.open("rb") as file:
        palette = tomllib.load(file)

    styles = "".join(f"@define-color gh_{name} #{value};\n"
                     for name, value in palette.items())
    hypr_colors = "".join(f"$gh_{name} = rgb({value})\n"
                          for name, value in palette.items())

    def read(path):
        return (source / path).read_text()

    def write(path, content):
        target = destination / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content)

    for component in ("waybar", "nwg-dock-hyprland"):
        path = f"{component}/style.css"
        write(path, css_colors(read(path)))
        write(f"{component}/github-dark.css", styles)

    bar_config = "waybar/config.jsonc"
    write(bar_config, replace_hex(read(bar_config), {
        "#89add7": "blue", "#a8c9ae": "green", "#ddb984": "yellow",
    }, {role: f"#{hex_value}" for role, hex_value in palette.items()}))

    gtk = "gtk-4.0/gtk.css"
    if (source / gtk).is_file():
        write(gtk, replace_hex(read(gtk), {
            "192233": "surface", "d9d0bf": "text", "101522": "inset",
            "111827": "base", "89add7": "blue", "29394f": "raised",
        }, palette))

    write("hypr/github-dark.conf", hypr_colors)
    ui = read("hypr/desktop-ui.conf")
    ui = ui.replace("rgba(89add7ff) rgba(b9afe0ff)", "$gh_blue $gh_purple")
    ui = ui.replace("rgba(354967ff)", "$gh_border")
    if not ui.startswith("source = github-dark.conf\n"):
        ui = "source = github-dark.conf\n\n" + ui
    write("hypr/desktop-ui.conf", ui)

    for path in ("hyprland.conf", "control-bindings.conf", "animations.conf", "scrolling.conf", "local.conf"):
        if (source / "hypr" / path).is_file():
            shutil.copyfile(source / "hypr" / path, destination / "hypr" / path)

    lock = {
        "111827": "base", "d9d0bf": "text", "89add7": "blue",
        "b9afe0": "purple", "ddb984": "yellow", "e38c7c": "red", "192233": "surface",
    }
    launcher = {
        "0a1427": "base", "d9d0bf": "text", "89add7": "blue",
        "233651": "selection", "ddb984": "yellow",
    }
    notifications = {
        "172744": "surface", "d9d0bf": "text", "89add7": "blue", "e38c7c": "red",
    }
    for path, colors in (
        ("hypr/hyprlock.conf", lock),
        ("fuzzel/fuzzel.ini", launcher),
        ("mako/config", notifications),
    ):
        write(path, replace_hex(read(path), colors, palette))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path.home() / ".config")
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=False)
    stage(args.source, args.destination)
