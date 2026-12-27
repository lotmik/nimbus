"""Starts Nimbus at login."""
from __future__ import annotations

import sys
import winreg

BACKGROUND = "--background"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def available() -> bool:
    return bool(getattr(sys, "frozen", False))


def is_enabled() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, "Nimbus")
    except FileNotFoundError:
        return False
    return True


def set_enabled(enabled: bool) -> None:
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
        if enabled:
            command = f'"{sys.executable}" {BACKGROUND}'
            winreg.SetValueEx(key, "Nimbus", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "Nimbus")
            except FileNotFoundError:
                pass
