from __future__ import annotations

import unittest

from nimbus.features.rules.models import Rule

try:
    from nimbus.desktop.typing_state import DeadKeys, TypingState, utf16_units
except ModuleNotFoundError as error:
    raise unittest.SkipTest("Linux packages leave out nimbus.desktop") from error


class DeadKeysTest(unittest.TestCase):
    def test_combines_with_the_next_key(self) -> None:
        cases = [
            ("´", "e", "é"),
            ("^", "o", "ô"),
            ("~", " ", "~"),
            ("´", "x", "´x"),
            ("´", "é", "é"),  # Already combined by Windows.
            ("´", "´x", "´x"),
        ]
        for dead, key, expected in cases:
            with self.subTest(dead=dead, key=key):
                keys = DeadKeys()
                self.assertEqual(keys.feed(dead, is_dead=True), "")
                self.assertEqual(keys.feed(key, is_dead=False), expected)
                self.assertEqual(keys.feed("a", is_dead=False), "a")

    def test_two_dead_keys(self) -> None:
        keys = DeadKeys()
        keys.feed("^", is_dead=True)
        self.assertEqual(keys.feed("^", is_dead=True), "^^")


class TypingStateTest(unittest.TestCase):
    def setUp(self) -> None:
        self.state = TypingState([Rule("^^", "up"), Rule("brb", "back")], True)

    def test_two_characters_from_one_key(self) -> None:
        self.assertIsNone(self.state.text("^^"))
        match = self.state.whitespace()
        self.assertEqual(match and match.replacement, "up")

    def test_other_keys_start_over(self) -> None:
        for character in "brb":
            self.state.text(character)
        self.state.text("\x1b")
        self.assertIsNone(self.state.whitespace())

    def test_utf16_units(self) -> None:
        self.assertEqual(utf16_units("a😀"), [0x61, 0xD83D, 0xDE00])


if __name__ == "__main__":
    unittest.main()
