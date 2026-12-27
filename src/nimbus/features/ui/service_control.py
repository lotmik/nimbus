"""Starts and watches the background service through systemd."""
from __future__ import annotations

import os
from collections.abc import Callable

from gi.repository import Gio, GLib

from nimbus.features.backend.linux_input import keyboard_devices
from nimbus.paths import SERVICE_NAME


def start(done: Callable[[], object]) -> None:
    """Start the service now and at every login."""
    _systemctl(["enable", "--now", SERVICE_NAME], lambda _success: done())


def check(done: Callable[[bool], object]) -> None:
    _systemctl(["is-active", "--quiet", SERVICE_NAME], done)


def problem() -> str:
    readable = all(os.access(item.path, os.R_OK) for item in keyboard_devices())
    if not readable or not os.access("/dev/uinput", os.W_OK):
        return "Restart your computer to finish the installation"
    return "Nimbus is not running"


def _systemctl(arguments: list[str], done: Callable[[bool], object]) -> None:
    def finished(process: Gio.Subprocess, result: Gio.AsyncResult) -> None:
        try:
            process.wait_finish(result)
        except GLib.Error:
            done(False)
        else:
            done(process.get_successful())

    try:
        process = Gio.Subprocess.new(
            ["systemctl", "--user", *arguments],
            Gio.SubprocessFlags.STDOUT_SILENCE | Gio.SubprocessFlags.STDERR_SILENCE,
        )
    except GLib.Error:
        done(False)
        return
    process.wait_async(None, finished)
