from __future__ import annotations

import os
import sys
from pathlib import Path


APP_ID = "io.github.lotmik.Nimbus"
SERVICE_NAME = f"{APP_ID}.service"


def config_home() -> Path:
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"])
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def config_dir() -> Path:
    name = "Nimbus" if sys.platform in ("win32", "darwin") else "nimbus"
    return config_home() / name


def rules_path() -> Path:
    return config_dir() / "rules.json"


def settings_path() -> Path:
    return config_dir() / "settings.json"
