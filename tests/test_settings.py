from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from nimbus.features.settings import NimbusSettings, SettingsStore


class SettingsStoreTest(unittest.TestCase):
    def test_save_and_load_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "settings.json"
            store = SettingsStore(path)
            store.save(NimbusSettings(enabled=False))
            self.assertEqual(store.load(), NimbusSettings(enabled=False))

    def test_rejects_invalid_enabled_value(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "settings.json"
            path.write_text('{"enabled": "yes"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "enabled"):
                SettingsStore(path).load()


if __name__ == "__main__":
    unittest.main()
