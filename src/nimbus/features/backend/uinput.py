from __future__ import annotations

import fcntl
import os
import struct
import time

from nimbus.features.backend import keycodes
from nimbus.features.backend.layout import Stroke


UI_SET_EVBIT = 0x40045564
UI_SET_KEYBIT = 0x40045565
UI_DEV_CREATE = 0x5501
UI_DEV_DESTROY = 0x5502

BUS_USB = 0x03
UINPUT_USER_DEV_STRUCT = struct.Struct("80sHHHHi" + "i" * 64 * 4)
INPUT_EVENT_STRUCT = struct.Struct("llHHi")
# The kernel queues only 64 events per reader. Typing faster than the desktop
# reads would silently drop characters from longer replacements.
EVENT_DELAY_SECONDS = 0.002
DEVICE_READY_SECONDS = 0.5


class UInputError(RuntimeError):
    pass


class UInputKeyboard:
    def __init__(
        self,
        device_path: str = "/dev/uinput",
        name: str = "Nimbus Virtual Keyboard",
    ) -> None:
        self._name = name
        self._fd: int | None = None
        try:
            self._fd = os.open(device_path, os.O_WRONLY | os.O_NONBLOCK)
        except PermissionError as error:
            raise UInputError(f"Nimbus cannot write to {device_path}.") from error
        self._configure()

    def close(self) -> None:
        if self._fd is None:
            return
        fcntl.ioctl(self._fd, UI_DEV_DESTROY)
        os.close(self._fd)
        self._fd = None

    def forward_event(self, event_type: int, code: int, value: int) -> None:
        self._write_event(event_type, code, value)

    def sync(self) -> None:
        self._write_event(keycodes.EV_SYN, keycodes.SYN_REPORT, 0)
        time.sleep(EVENT_DELAY_SECONDS)

    def tap_key(self, code: int) -> None:
        self._write_key(code, keycodes.KEY_PRESS)
        self.sync()
        self._write_key(code, keycodes.KEY_RELEASE)
        self.sync()

    def release_key(self, code: int) -> None:
        self._write_key(code, keycodes.KEY_RELEASE)
        self.sync()

    def backspace(self, count: int) -> None:
        for _index in range(count):
            self.tap_key(keycodes.KEY_BACKSPACE)

    def press_key(self, code: int) -> None:
        self._write_key(code, keycodes.KEY_PRESS)
        self.sync()

    def tap_stroke(self, stroke: Stroke) -> None:
        modifiers = [
            code
            for active, code in (
                (stroke.ctrl, keycodes.KEY_LEFTCTRL),
                (stroke.shift, keycodes.KEY_LEFTSHIFT),
                (stroke.altgr, keycodes.KEY_RIGHTALT),
            )
            if active
        ]
        for code in modifiers:
            self.press_key(code)
        self.tap_key(stroke.code)
        for code in reversed(modifiers):
            self.release_key(code)

    def switch_input_source(self, steps: int) -> None:
        self.press_key(keycodes.KEY_LEFTMETA)
        for _index in range(steps):
            self.tap_key(keycodes.KEY_SPACE)
        self.release_key(keycodes.KEY_LEFTMETA)

    def _configure(self) -> None:
        assert self._fd is not None
        fcntl.ioctl(self._fd, UI_SET_EVBIT, keycodes.EV_KEY)
        fcntl.ioctl(self._fd, UI_SET_EVBIT, keycodes.EV_SYN)
        for code in range(1, keycodes.KEY_MAX + 1):
            fcntl.ioctl(self._fd, UI_SET_KEYBIT, code)
        payload = UINPUT_USER_DEV_STRUCT.pack(
            self._name.encode(),
            BUS_USB,
            0x4E42,
            0x0001,
            0x0001,
            0,
            *([0] * 64 * 4),
        )
        os.write(self._fd, payload)
        fcntl.ioctl(self._fd, UI_DEV_CREATE)
        time.sleep(DEVICE_READY_SECONDS)

    def _write_key(self, code: int, value: int) -> None:
        self._write_event(keycodes.EV_KEY, code, value)

    def _write_event(self, event_type: int, code: int, value: int) -> None:
        assert self._fd is not None
        now = time.time()
        seconds = int(now)
        microseconds = int((now - seconds) * 1_000_000)
        os.write(
            self._fd,
            INPUT_EVENT_STRUCT.pack(seconds, microseconds, event_type, code, value),
        )
