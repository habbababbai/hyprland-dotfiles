"""Locate helper scripts in the installed tree or source checkout."""

from pathlib import Path


def script_path(name):
    module = Path(__file__).resolve().parent
    installed = module.parent / "scripts"
    directory = installed if installed.is_dir() else module.parents[1] / "scripts"
    return directory / name
