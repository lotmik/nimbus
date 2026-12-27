"""Keyboard layout access through libxkbcommon.

Reading keys and typing text both use the layout that is active in GNOME, so
every character the layout can produce works in triggers and replacements.
"""
from __future__ import annotations

import ctypes
import os
from dataclasses import dataclass
from functools import lru_cache

from nimbus.features.backend import keycodes

EVDEV_OFFSET = 8
KEY_NUMLOCK = 69
COMPOSE_COMPOSING = 1
COMPOSE_COMPOSED = 2
COMPOSE_CANCELLED = 3
MODIFIER_KEYSYMS = range(0xFFE1, 0xFFEF)
LEVEL3_KEYSYM = 0xFE03
ISO_KEYSYMS = range(0xFE01, 0xFE14)

TYPING_KEYS = (
    *range(keycodes.KEY_1, keycodes.KEY_EQUAL + 1),
    *range(keycodes.KEY_Q, keycodes.KEY_RIGHTBRACE + 1),
    *range(keycodes.KEY_A, keycodes.KEY_GRAVE + 1),
    *range(keycodes.KEY_BACKSLASH, keycodes.KEY_SLASH + 1),
    keycodes.KEY_SPACE,
    keycodes.KEY_102ND,
)


@dataclass(frozen=True, slots=True)
class Stroke:
    code: int
    shift: bool = False
    altgr: bool = False
    ctrl: bool = False


class _RuleNames(ctypes.Structure):
    _fields_ = [
        (name, ctypes.c_char_p)
        for name in ("rules", "model", "layout", "variant", "options")
    ]


@lru_cache(maxsize=1)
def _xkb() -> ctypes.CDLL:
    lib = ctypes.CDLL("libxkbcommon.so.0")
    pointer, uint32, integer = ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int
    signatures = {
        "xkb_context_new": (pointer, [integer]),
        "xkb_keymap_new_from_names": (
            pointer,
            [pointer, ctypes.POINTER(_RuleNames), integer],
        ),
        "xkb_state_new": (pointer, [pointer]),
        "xkb_state_unref": (None, [pointer]),
        "xkb_state_update_key": (integer, [pointer, uint32, integer]),
        "xkb_state_key_get_one_sym": (uint32, [pointer, uint32]),
        "xkb_state_key_get_utf32": (uint32, [pointer, uint32]),
        "xkb_compose_table_new_from_locale": (
            pointer,
            [pointer, ctypes.c_char_p, integer],
        ),
        "xkb_compose_state_new": (pointer, [pointer, integer]),
        "xkb_compose_state_reset": (None, [pointer]),
        "xkb_compose_state_feed": (integer, [pointer, uint32]),
        "xkb_compose_state_get_status": (integer, [pointer]),
        "xkb_compose_state_get_utf8": (
            integer,
            [pointer, ctypes.c_char_p, ctypes.c_size_t],
        ),
    }
    for name, (result, arguments) in signatures.items():
        function = getattr(lib, name)
        function.restype = result
        function.argtypes = arguments
    return lib


@lru_cache(maxsize=1)
def _context() -> int:
    context = _xkb().xkb_context_new(0)
    if not context:
        raise RuntimeError("Nimbus cannot initialize libxkbcommon.")
    return context


@lru_cache(maxsize=1)
def _compose_table() -> int | None:
    locale = (
        os.environ.get("LC_ALL")
        or os.environ.get("LC_CTYPE")
        or os.environ.get("LANG")
        or "en_US.UTF-8"
    )
    for candidate in (locale, "en_US.UTF-8"):
        table = _xkb().xkb_compose_table_new_from_locale(
            _context(), candidate.encode(), 0
        )
        if table:
            return table
    return None


class Composer:
    """Combines dead keys with the following key, like the applications do."""

    def __init__(self) -> None:
        table = _compose_table()
        self._state = _xkb().xkb_compose_state_new(table, 0) if table else None

    @property
    def composing(self) -> bool:
        return (
            self._state is not None
            and _xkb().xkb_compose_state_get_status(self._state) == COMPOSE_COMPOSING
        )

    def reset(self) -> None:
        if self._state is not None:
            _xkb().xkb_compose_state_reset(self._state)

    def feed(self, keysym: int, text: str) -> str | None:
        """Return typed text, "" while composing, or None for no text."""
        if self._state is None:
            return text or None
        lib = _xkb()
        lib.xkb_compose_state_feed(self._state, keysym)
        status = lib.xkb_compose_state_get_status(self._state)
        if status == COMPOSE_COMPOSING:
            return ""
        if status == COMPOSE_COMPOSED:
            buffer = ctypes.create_string_buffer(64)
            lib.xkb_compose_state_get_utf8(self._state, buffer, len(buffer))
            self.reset()
            return buffer.value.decode("utf-8")
        self.reset()
        if status == COMPOSE_CANCELLED:
            return None
        return text or None


class KeyboardLayout:
    def __init__(self, source: str, options: tuple[str, ...] = ()) -> None:
        name, _, variant = source.partition("+")
        names = _RuleNames(
            b"evdev",
            b"pc105",
            name.encode(),
            variant.encode(),
            ",".join(options).encode(),
        )
        self.source = source
        self._keymap = _xkb().xkb_keymap_new_from_names(
            _context(), ctypes.byref(names), 0
        )
        if not self._keymap:
            raise ValueError(f"Unknown keyboard layout: {source}")
        self._states: dict[tuple[bool, bool, bool, bool], int] = {}
        # On some layouts, such as "us", the right Alt key is a plain Alt.
        self.has_altgr = self.lookup(keycodes.KEY_RIGHTALT)[0] == LEVEL3_KEYSYM
        self._strokes = self._build_strokes()

    def lookup(
        self,
        code: int,
        shift: bool = False,
        altgr: bool = False,
        caps: bool = False,
        num: bool = False,
    ) -> tuple[int, str]:
        """Return the keysym and its text ("" if it has none)."""
        state = self._state((shift, altgr, caps, num))
        keysym = _xkb().xkb_state_key_get_one_sym(state, code + EVDEV_OFFSET)
        codepoint = _xkb().xkb_state_key_get_utf32(state, code + EVDEV_OFFSET)
        text = chr(codepoint) if codepoint >= 0x20 and codepoint != 0x7F else ""
        return keysym, text

    def strokes(self, character: str) -> tuple[Stroke, ...] | None:
        return self._strokes.get(character)

    def _state(self, modifiers: tuple[bool, bool, bool, bool]) -> int:
        if modifiers in self._states:
            return self._states[modifiers]
        lib = _xkb()
        state = lib.xkb_state_new(self._keymap)
        shift, altgr, caps, num = modifiers
        for active, code in ((caps, keycodes.KEY_CAPSLOCK), (num, KEY_NUMLOCK)):
            if active:
                lib.xkb_state_update_key(state, code + EVDEV_OFFSET, 1)
                lib.xkb_state_update_key(state, code + EVDEV_OFFSET, 0)
        for active, code in (
            (shift, keycodes.KEY_LEFTSHIFT),
            (altgr, keycodes.KEY_RIGHTALT),
        ):
            if active:
                lib.xkb_state_update_key(state, code + EVDEV_OFFSET, 1)
        self._states[modifiers] = state
        return state

    def _build_strokes(self) -> dict[str, tuple[Stroke, ...]]:
        direct: dict[str, tuple[Stroke, ...]] = {}
        plain: list[tuple[int, str, Stroke]] = []
        dead: dict[int, Stroke] = {}
        combinations = [(False, False), (True, False)]
        if self.has_altgr:
            combinations += [(False, True), (True, True)]
        for shift, altgr in combinations:
            for code in TYPING_KEYS:
                keysym, text = self.lookup(code, shift, altgr)
                stroke = Stroke(code, shift, altgr)
                if text:
                    plain.append((keysym, text, stroke))
                    direct.setdefault(text, (stroke,))
                elif 0xFE50 <= keysym <= 0xFE93:
                    dead.setdefault(keysym, stroke)
        composer = Composer()
        for dead_keysym, dead_stroke in dead.items():
            for keysym, text, stroke in plain:
                composer.reset()
                if composer.feed(dead_keysym, "") != "":
                    break
                composed = composer.feed(keysym, text)
                if composed and len(composed) == 1:
                    direct.setdefault(composed, (dead_stroke, stroke))
        return direct


def is_modifier_keysym(keysym: int) -> bool:
    return keysym in MODIFIER_KEYSYMS or keysym in ISO_KEYSYMS
