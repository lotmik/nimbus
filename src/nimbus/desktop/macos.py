"""Reads and types on macOS with an event tap.

The tap runs on the main run loop, which Qt drives, because macOS only allows
the keyboard layout to be read there.
"""
from __future__ import annotations

import ctypes
import sys
from ctypes import c_bool, c_int64, c_long, c_uint8, c_uint16, c_uint32, c_uint64
from ctypes import c_ulong, c_void_p

from nimbus.desktop.typing_state import (
    TypingState,
    normalize_newlines,
    utf16_units,
)

_FRAMEWORKS = "/System/Library/Frameworks"
services = ctypes.CDLL(
    f"{_FRAMEWORKS}/ApplicationServices.framework/ApplicationServices"
)
carbon = ctypes.CDLL(f"{_FRAMEWORKS}/Carbon.framework/Carbon")
foundation = ctypes.CDLL(f"{_FRAMEWORKS}/CoreFoundation.framework/CoreFoundation")

SESSION_TAP = 1
HEAD_INSERT = 0
ACTIVE_TAP = 0
LEFT_MOUSE_DOWN, RIGHT_MOUSE_DOWN, KEY_DOWN, OTHER_MOUSE_DOWN = 1, 3, 10, 25
TAP_DISABLED = (0xFFFFFFFE, 0xFFFFFFFF)
FIELD_KEYCODE = 9

FLAG_CAPS = 1 << 16
FLAG_SHIFT = 1 << 17
FLAG_CONTROL = 1 << 18
FLAG_OPTION = 1 << 19
FLAG_COMMAND = 1 << 20

KEY_RETURN, KEY_TAB, KEY_SPACE, KEY_DELETE, KEY_ENTER = 36, 48, 49, 51, 76
WHITESPACE = (KEY_RETURN, KEY_TAB, KEY_SPACE, KEY_ENTER)

# CGEventKeyboardSetUnicodeString ignores everything after 20 units.
MAX_UNITS = 20


def _declare(library, name, result, *arguments):  # type: ignore[no-untyped-def]
    function = getattr(library, name)
    function.restype = result
    function.argtypes = arguments
    return function


CALLBACK = ctypes.CFUNCTYPE(c_void_p, c_void_p, c_uint32, c_void_p, c_void_p)

_tap_create = _declare(
    services, "CGEventTapCreate", c_void_p,
    c_uint32, c_uint32, c_uint32, c_uint64, CALLBACK, c_void_p,
)  # fmt: skip
_tap_enable = _declare(services, "CGEventTapEnable", None, c_void_p, c_bool)
_tap_is_enabled = _declare(services, "CGEventTapIsEnabled", c_bool, c_void_p)
_tap_post = _declare(services, "CGEventTapPostEvent", None, c_void_p, c_void_p)
_event_flags = _declare(services, "CGEventGetFlags", c_uint64, c_void_p)
_event_set_flags = _declare(services, "CGEventSetFlags", None, c_void_p, c_uint64)
_event_field = _declare(
    services, "CGEventGetIntegerValueField", c_int64, c_void_p, c_uint32
)
_event_create = _declare(
    services, "CGEventCreateKeyboardEvent", c_void_p, c_void_p, c_uint16, c_bool
)
_event_set_text = _declare(
    services, "CGEventKeyboardSetUnicodeString", None, c_void_p, c_ulong, c_void_p
)
_is_trusted = _declare(services, "AXIsProcessTrusted", c_bool)
_is_trusted_with_options = _declare(
    services, "AXIsProcessTrustedWithOptions", c_bool, c_void_p
)

_release = _declare(foundation, "CFRelease", None, c_void_p)
_data_pointer = _declare(foundation, "CFDataGetBytePtr", c_void_p, c_void_p)
_equal = _declare(foundation, "CFEqual", c_bool, c_void_p, c_void_p)
_dictionary_create = _declare(
    foundation, "CFDictionaryCreate", c_void_p,
    c_void_p, c_void_p, c_void_p, c_long, c_void_p, c_void_p,
)  # fmt: skip
_port_source = _declare(
    foundation, "CFMachPortCreateRunLoopSource", c_void_p, c_void_p, c_void_p, c_long
)
_port_invalidate = _declare(foundation, "CFMachPortInvalidate", None, c_void_p)
_main_loop = _declare(foundation, "CFRunLoopGetMain", c_void_p)
_loop_add = _declare(
    foundation, "CFRunLoopAddSource", None, c_void_p, c_void_p, c_void_p
)
_loop_remove = _declare(
    foundation, "CFRunLoopRemoveSource", None, c_void_p, c_void_p, c_void_p
)

_input_source = _declare(carbon, "TISCopyCurrentKeyboardInputSource", c_void_p)
_layout_source = _declare(carbon, "TISCopyCurrentKeyboardLayoutInputSource", c_void_p)
_source_property = _declare(
    carbon, "TISGetInputSourceProperty", c_void_p, c_void_p, c_void_p
)
_keyboard_type = _declare(carbon, "LMGetKbdType", c_uint8)
_translate = _declare(
    carbon, "UCKeyTranslate", ctypes.c_int32,
    c_void_p, c_uint16, c_uint16, c_uint32, c_uint32, c_uint32,
    ctypes.POINTER(c_uint32), c_ulong, ctypes.POINTER(c_ulong), c_void_p,
)  # fmt: skip


def _constant(library: ctypes.CDLL, name: str) -> c_void_p:
    return c_void_p.in_dll(library, name)


COMMON_MODES = _constant(foundation, "kCFRunLoopCommonModes")
LAYOUT_DATA = _constant(carbon, "kTISPropertyUnicodeKeyLayoutData")
SOURCE_TYPE = _constant(carbon, "kTISPropertyInputSourceType")
PLAIN_LAYOUT = _constant(carbon, "kTISTypeKeyboardLayout")


class KeyboardHook:
    def __init__(self, state: TypingState) -> None:
        self._state = state
        self._dead_state = c_uint32(0)
        self._callback = CALLBACK(self._on_event)
        self._tap: int | None = None
        self._source: int | None = None

    @property
    def needs_permission(self) -> bool:
        return not _is_trusted()

    @property
    def running(self) -> bool:
        return self._tap is not None and _tap_is_enabled(self._tap)

    def start(self) -> bool:
        """Start, or stop when the permission is gone.

        A tap that outlives its permission can block the whole keyboard.
        """
        if self.needs_permission:
            self.stop()
            return False
        if self._tap is None:
            events = (LEFT_MOUSE_DOWN, RIGHT_MOUSE_DOWN, OTHER_MOUSE_DOWN, KEY_DOWN)
            self._tap = _tap_create(
                SESSION_TAP,
                HEAD_INSERT,
                ACTIVE_TAP,
                sum(1 << event for event in events),
                self._callback,
                None,
            )
            if self._tap is None:
                return False
            self._source = _port_source(None, self._tap, 0)
            _loop_add(_main_loop(), self._source, COMMON_MODES)
        if not _tap_is_enabled(self._tap):
            _tap_enable(self._tap, True)
        return self.running

    def stop(self) -> None:
        if self._tap is None:
            return
        _tap_enable(self._tap, False)
        _loop_remove(_main_loop(), self._source, COMMON_MODES)
        _port_invalidate(self._tap)
        _release(self._source)
        _release(self._tap)
        self._tap = self._source = None
        self._reset()

    def ask_for_permission(self) -> None:
        """Add Nimbus to the Accessibility list and let macOS explain it."""
        keys = (c_void_p * 1)(
            _constant(services, "kAXTrustedCheckOptionPrompt").value
        )
        values = (c_void_p * 1)(_constant(foundation, "kCFBooleanTrue").value)
        options = _dictionary_create(None, keys, values, 1, None, None)
        _is_trusted_with_options(options)
        _release(options)

    def _on_event(self, proxy: int, kind: int, event: int, _info: int) -> int:
        try:
            if kind in TAP_DISABLED:
                self._reset()
                if self._tap is not None and _is_trusted():
                    _tap_enable(self._tap, True)
            elif kind == KEY_DOWN:
                self._on_key_down(proxy, event)
            else:
                self._reset()  # A click moves the cursor.
        except Exception as error:  # A failure must never block the keyboard.
            self._reset()
            print(f"nimbus: {type(error).__name__}", file=sys.stderr or None)
        return event

    def _on_key_down(self, proxy: int, event: int) -> None:
        flags = _event_flags(event)
        key = _event_field(event, FIELD_KEYCODE)
        if not self._state.enabled or flags & (FLAG_COMMAND | FLAG_CONTROL):
            self._reset()
            return
        option = bool(flags & FLAG_OPTION)
        if key == KEY_DELETE and not option:
            if self._dead_state.value:
                self._dead_state.value = 0
            else:
                self._state.backspace()
            return
        if key in WHITESPACE and not option and not self._dead_state.value:
            match = self._state.whitespace()
        else:
            text = self._text(key, flags)
            if text is None:
                self._reset()
                return
            match = self._state.text(text) if text else None
        if match is None:
            return
        # Posted events arrive before the current one, so the key that completed
        # the trigger follows the replacement.
        for _ in match.trigger:
            _press(proxy, KEY_DELETE)
        lines = normalize_newlines(match.replacement).split("\n")
        for number, line in enumerate(lines):
            if number:  # Shift+Return, so that chats do not send yet.
                _press(proxy, KEY_RETURN, FLAG_SHIFT)
            for index, part in enumerate(line.split("\t")):
                if index:
                    _press(proxy, KEY_TAB)
                for chunk in _chunks(part):
                    _press(proxy, 0, text=chunk)

    def _text(self, key: int, flags: int) -> str | None:
        """The characters a key types, "" for a dead key, None for other keys."""
        source = _input_source()
        try:
            kind = _source_property(source, SOURCE_TYPE)
            if not kind or not _equal(kind, PLAIN_LAYOUT):
                return None  # An input method, as for Chinese or Japanese.
        finally:
            _release(source)
        modifiers = (
            (0x02 if flags & FLAG_SHIFT else 0)
            | (0x04 if flags & FLAG_CAPS else 0)
            | (0x08 if flags & FLAG_OPTION else 0)
        )
        layout = _layout_source()
        try:
            data = _source_property(layout, LAYOUT_DATA)
            if not data:
                return None
            buffer = (c_uint16 * 8)()
            length = c_ulong(0)
            status = _translate(
                _data_pointer(data),
                key,
                0,
                modifiers,
                _keyboard_type(),
                0,
                ctypes.byref(self._dead_state),
                len(buffer),
                ctypes.byref(length),
                buffer,
            )
        finally:
            _release(layout)
        if status != 0:
            return None
        if length.value == 0:
            return "" if self._dead_state.value else None
        text = bytes(buffer)[: length.value * 2].decode("utf-16-le", "replace")
        return text if text.isprintable() else None

    def _reset(self) -> None:
        self._state.reset()
        self._dead_state.value = 0


def _press(proxy: int, key: int, flags: int = 0, text: list[int] | None = None) -> None:
    for down in (True, False):
        event = _event_create(None, key, down)
        _event_set_flags(event, flags)
        if text is not None:
            _event_set_text(event, len(text), (c_uint16 * len(text))(*text))
        _tap_post(proxy, event)
        _release(event)


def _chunks(text: str) -> list[list[int]]:
    """Split text for single events without cutting a character in half."""
    chunks: list[list[int]] = [[]]
    for character in text:
        units = utf16_units(character)
        if len(chunks[-1]) + len(units) > MAX_UNITS:
            chunks.append([])
        chunks[-1] += units
    return [chunk for chunk in chunks if chunk]
