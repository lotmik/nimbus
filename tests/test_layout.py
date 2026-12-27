from __future__ import annotations

import unittest

from nimbus.features.backend.keycodes import KEY_Q, KEY_SLASH
from nimbus.features.backend.layout import KeyboardLayout


class LayoutTest(unittest.TestCase):
    def setUp(self) -> None:
        self.layout = KeyboardLayout("de", ("lv3:ralt_switch",))

    def test_reads_symbols(self) -> None:
        self.assertEqual(self.layout.lookup(KEY_Q, altgr=True)[1], "@")
        self.assertEqual(self.layout.lookup(KEY_SLASH)[1], "-")
        self.assertEqual(self.layout.lookup(KEY_SLASH, shift=True)[1], "_")

    def test_can_type_all_ascii_and_german_text(self) -> None:
        wanted = [chr(code) for code in range(0x20, 0x7F)] + list("äöüÄÖÜßẞ€„“–→éàô")
        self.assertEqual([c for c in wanted if not self.layout.strokes(c)], [])

    def test_right_alt_is_only_altgr_where_the_layout_says_so(self) -> None:
        self.assertTrue(self.layout.has_altgr)
        self.assertFalse(KeyboardLayout("us").has_altgr)


if __name__ == "__main__":
    unittest.main()
