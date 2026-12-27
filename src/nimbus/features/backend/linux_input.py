from __future__ import annotations

import ctypes
import os
import re
import select
import struct
from dataclasses import dataclass
from pathlib import Path

from nimbus.features.backend.keycodes import EV_KEY, KEY_A, KEY_ENTER, KEY_SPACE, KEY_Z


EVENT_STRUCT = struct.Struct("llHHi")
EVIOCGRAB = 0x40044590
KEY_STATE_BYTES = 96
EVIOCGKEY = 0x80004518 | (KEY_STATE_BYTES << 16)
EVIOCGLED = 0x80004519 | (8 << 16)
LED_NUML = 0
LED_CAPSL = 1


@dataclass(frozen=True, slots=True)
class InputEvent:
    event_type: int
    code: int
    value: int


@dataclass(frozen=True, slots=True)
class KeyboardDevice:
    path: Path
    name: str


class InputPermissionError(RuntimeError):
    pass


def keyboard_devices() -> list[KeyboardDevice]:
    devices: list[KeyboardDevice] = []
    for block in _input_device_blocks():
        name = _match_line(block, r'N: Name="(.+)"')
        handlers = _match_line(block, r"H: Handlers=(.+)")
        ev_bits = _match_line(block, r"B: EV=(.+)")
        if name is None or handlers is None or ev_bits is None:
            continue
        if "Nimbus Virtual Keyboard" in name:
            continue
        if "Sysfs=/devices/virtual/input/" in block:
            continue
        if not _has_typing_keys(_match_line(block, r"B: KEY=(.+)")):
            continue
        event_name = _event_handler(handlers)
        if event_name is None:
            continue
        if "kbd" not in handlers.split():
            continue
        if not _has_ev_key(ev_bits):
            continue
        devices.append(KeyboardDevice(Path("/dev/input") / event_name, name))
    return devices


class EventDevice:
    def __init__(self, device: KeyboardDevice) -> None:
        self.device = device
        self._fd: int | None = None
        self._buffer = bytearray()

    @property
    def fd(self) -> int:
        if self._fd is None:
            raise RuntimeError(f"Device is not open: {self.device.path}")
        return self._fd

    def open(self) -> None:
        try:
            self._fd = os.open(self.device.path, os.O_RDONLY | os.O_NONBLOCK)
        except PermissionError as error:
            raise InputPermissionError(
                f"Nimbus cannot read {self.device.path} ({self.device.name})."
            ) from error

    def grab(self) -> None:
        import fcntl

        fcntl.ioctl(self.fd, EVIOCGRAB, 1)

    def has_pressed_keys(self) -> bool:
        import fcntl

        state = fcntl.ioctl(self.fd, EVIOCGKEY, bytes(KEY_STATE_BYTES))
        return any(state)

    def led(self, number: int) -> bool:
        import fcntl

        state = fcntl.ioctl(self.fd, EVIOCGLED, bytes(8))
        return bool(state[0] & (1 << number))

    def ungrab(self) -> None:
        import fcntl

        if self._fd is not None:
            fcntl.ioctl(self._fd, EVIOCGRAB, 0)

    def read_events(self) -> list[InputEvent]:
        events: list[InputEvent] = []
        while True:
            try:
                chunk = os.read(self.fd, EVENT_STRUCT.size * 64)
            except BlockingIOError:
                break
            if not chunk:
                break
            self._buffer.extend(chunk)
        while len(self._buffer) >= EVENT_STRUCT.size:
            raw = bytes(self._buffer[: EVENT_STRUCT.size])
            del self._buffer[: EVENT_STRUCT.size]
            _seconds, _micros, event_type, code, value = EVENT_STRUCT.unpack(raw)
            events.append(InputEvent(event_type, code, value))
        return events

    def close(self) -> None:
        if self._fd is None:
            return
        try:
            self.ungrab()
        except OSError:
            pass  # The keyboard was unplugged.
        os.close(self._fd)
        self._fd = None


def seat_belongs_to_user() -> bool:
    """Whether this user's session is the one on screen."""
    try:
        libsystemd = ctypes.CDLL("libsystemd.so.0")
    except OSError:
        return True
    # Negative means unknown, for example without logind.
    return libsystemd.sd_uid_is_on_seat(os.getuid(), 1, b"seat0") != 0


def wait_for_events(
    devices: list[EventDevice],
    timeout_seconds: float | None = None,
) -> list[EventDevice]:
    if not devices:
        return []
    readable, _writable, _errors = select.select(
        [device.fd for device in devices],
        [],
        [],
        timeout_seconds,
    )
    by_fd = {device.fd: device for device in devices}
    return [by_fd[fd] for fd in readable]


def _input_device_blocks() -> list[str]:
    path = Path("/proc/bus/input/devices")
    if not path.exists():
        return []
    return [block for block in path.read_text(encoding="utf-8").split("\n\n") if block]


def _match_line(block: str, pattern: str) -> str | None:
    match = re.search(pattern, block, flags=re.MULTILINE)
    return match.group(1) if match else None


def _event_handler(handlers: str) -> str | None:
    for handler in handlers.split():
        if handler.startswith("event"):
            return handler
    return None


def _has_ev_key(ev_bits: str) -> bool:
    try:
        first_word = int(ev_bits.split()[0], 16)
    except (IndexError, ValueError):
        return False
    return bool(first_word & (1 << EV_KEY))


def _has_typing_keys(key_bits: str | None) -> bool:
    if key_bits is None:
        return False
    bits = 0
    for word in key_bits.split():
        bits = (bits << 64) | int(word, 16)
    return all(bits & (1 << code) for code in (KEY_A, KEY_Z, KEY_SPACE, KEY_ENTER))
