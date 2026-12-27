"""Types arbitrary text through the virtual keyboard."""
from __future__ import annotations

from collections.abc import Iterator

from nimbus.features.backend import keycodes
from nimbus.features.backend.input_sources import InputSources
from nimbus.features.backend.layout import KeyboardLayout, Stroke
from nimbus.features.backend.uinput import UInputKeyboard

CONTROL_KEYS = {
    "\n": Stroke(keycodes.KEY_ENTER, shift=True),
    "\t": Stroke(keycodes.KEY_TAB),
}


class TextTyper:
    def __init__(self, keyboard: UInputKeyboard, sources: InputSources) -> None:
        self._keyboard = keyboard
        self._sources = sources

    def type_text(self, text: str) -> None:
        layouts = self._sources.layouts()
        original = current = layouts[0]
        if not self._sources.can_switch():
            layouts = [original]
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        try:
            for character in text:
                target = _layout_for(character, current, layouts)
                if target is not current and self._sources.switch_to(
                    target, self._keyboard
                ):
                    current = target
                for stroke in _strokes(character, current):
                    self._keyboard.tap_stroke(stroke)
        finally:
            if current is not original:
                self._sources.switch_to(original, self._keyboard)


def _layout_for(
    character: str,
    current: KeyboardLayout,
    layouts: list[KeyboardLayout],
) -> KeyboardLayout:
    if character in CONTROL_KEYS:
        return current
    candidates = [current, *(item for item in layouts if item is not current)]
    for layout in candidates:
        if layout.strokes(character):
            return layout
    needed = f"u{ord(character):x}"
    for layout in candidates:
        if all(layout.strokes(item) for item in needed):
            return layout
    return current


def _strokes(character: str, layout: KeyboardLayout) -> Iterator[Stroke]:
    if character in CONTROL_KEYS:
        yield CONTROL_KEYS[character]
        return
    direct = layout.strokes(character)
    if direct:
        yield from direct
        return
    # Not on any configured layout, such as emoji: Ctrl+Shift+U, hex, Space.
    yield Stroke(keycodes.KEY_U, shift=True, ctrl=True)
    for digit in f"{ord(character):x}":
        yield from layout.strokes(digit) or ()
    yield Stroke(keycodes.KEY_SPACE)
