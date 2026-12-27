from __future__ import annotations

import unittest

from nimbus.features.backend.keycodes import KEY_G, KEY_SPACE
from nimbus.features.backend.service import KeyboardState, NimbusBackendService


class FakeKeyboard:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []

    def __getattr__(self, name: str):
        return lambda value=None: self.calls.append((name, value))


class ServiceStateTest(unittest.TestCase):
    def test_expansion_releases_pending_trigger_key_before_backspace(self) -> None:
        service = NimbusBackendService.__new__(NimbusBackendService)
        service._state = KeyboardState()
        service._devices = []
        service._state.forwarded_key_presses.add(KEY_G)
        keyboard = FakeKeyboard()
        service._keyboard = keyboard
        service._type_text = keyboard.type_text

        service._expand("mfg", "Mit freundlichen Grüßen", KEY_SPACE)

        self.assertEqual(
            keyboard.calls,
            [
                ("release_key", KEY_G),
                ("backspace", 3),
                ("type_text", "Mit freundlichen Grüßen"),
                ("tap_key", KEY_SPACE),
            ],
        )
        self.assertIn(KEY_G, service._state.suppressed_releases)
        self.assertNotIn(KEY_G, service._state.forwarded_key_presses)


if __name__ == "__main__":
    unittest.main()
