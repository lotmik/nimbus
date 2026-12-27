"""Starts Nimbus at login."""
from __future__ import annotations

import plistlib
import sys
from pathlib import Path

from nimbus.paths import APP_ID

BACKGROUND = "--background"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
AGENT = Path.home() / "Library" / "LaunchAgents" / f"{APP_ID}.plist"


def available() -> bool:
    return bool(getattr(sys, "frozen", False))


def is_enabled() -> bool:
    if sys.platform == "darwin":
        return AGENT.exists()
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, "Nimbus")
    except FileNotFoundError:
        return False
    return True


def set_enabled(enabled: bool) -> None:
    if sys.platform == "darwin":
        if not enabled:
            AGENT.unlink(missing_ok=True)
            return
        AGENT.parent.mkdir(parents=True, exist_ok=True)
        with AGENT.open("wb") as handle:
            plistlib.dump(
                {
                    "Label": APP_ID,
                    "ProgramArguments": [sys.executable, BACKGROUND],
                    "RunAtLoad": True,
                    "ProcessType": "Interactive",
                    "AssociatedBundleIdentifiers": [APP_ID],
                },
                handle,
            )
        return
    import winreg

    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if enabled:
            command = f'"{sys.executable}" {BACKGROUND}'
            winreg.SetValueEx(key, "Nimbus", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "Nimbus")
            except FileNotFoundError:
                pass
