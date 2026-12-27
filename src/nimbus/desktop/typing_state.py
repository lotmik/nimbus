"""What both keyboard hooks share: following the typed text and finding triggers."""
from __future__ import annotations

import unicodedata

from nimbus.features.rules.models import Rule
from nimbus.features.rules.runtime import ReplacementMatch, ReplacementRuntime

# Dead keys report the spacing accent. Unicode composes with the combining one.
COMBINING = {
    "´": "\u0301",
    "'": "\u0301",
    "`": "\u0300",
    "^": "\u0302",
    "~": "\u0303",
    "¨": "\u0308",
    '"': "\u0308",
    "¸": "\u0327",
    "˛": "\u0328",
    "ˇ": "\u030c",
    "˘": "\u0306",
    "˙": "\u0307",
    "°": "\u030a",
    "˚": "\u030a",
    "˝": "\u030b",
    "¯": "\u0304",
}


class DeadKeys:
    """Combines a dead key with the next key, as in ´ + e = é."""

    def __init__(self) -> None:
        self.pending = ""

    def reset(self) -> None:
        self.pending = ""

    def feed(self, text: str, is_dead: bool) -> str:
        pending, self.pending = self.pending, ""
        if is_dead:
            if pending:
                return pending + text
            self.pending = text
            return ""
        if not pending:
            return text
        if text == " ":
            return pending
        accent = COMBINING.get(pending, "")
        if text.startswith(pending) or (
            accent and unicodedata.normalize("NFD", text).endswith(accent)
        ):
            return text  # Windows had already combined both keys.
        composed = unicodedata.normalize("NFC", text + accent)
        return composed if accent and len(composed) == 1 else pending + text


class TypingState:
    def __init__(self, rules: list[Rule], enabled: bool) -> None:
        self._runtime = ReplacementRuntime(rules)
        self.enabled = enabled

    def update_rules(self, rules: list[Rule]) -> None:
        self._runtime.update_rules(rules)

    def reset(self) -> None:
        self._runtime.reset()

    def backspace(self) -> None:
        self._runtime.push_backspace()

    def whitespace(self) -> ReplacementMatch | None:
        return self._runtime.on_whitespace()

    def text(self, text: str) -> ReplacementMatch | None:
        """Follow one key press. Anything that is not text starts over."""
        if not text.isprintable() or any(character.isspace() for character in text):
            self.reset()
            return None
        if len(text) == 1:
            return self._runtime.push_text(text)
        for character in text:
            if self._runtime.push_text(character):
                self.reset()  # Two characters at once: too late to replace.
        return None


def normalize_newlines(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def utf16_units(text: str) -> list[int]:
    data = text.encode("utf-16-le")
    return [data[i] | data[i + 1] << 8 for i in range(0, len(data), 2)]
