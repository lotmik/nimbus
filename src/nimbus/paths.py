from __future__ import annotations

import os
from pathlib import Path


APP_ID = "io.github.lotmik.Nimbus"
SERVICE_NAME = f"{APP_ID}.service"


def config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")


def config_dir() -> Path:
    return config_home() / "nimbus"


def rules_path() -> Path:
    return config_dir() / "rules.json"


def settings_path() -> Path:
    return config_dir() / "settings.json"
