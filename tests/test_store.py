from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from nimbus.features.rules.models import Rule
from nimbus.features.rules.store import RuleStore


class RuleStoreTest(unittest.TestCase):
    def test_save_and_load_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / "rules.json"
            store = RuleStore(path)
            expected = [Rule("brb", "Be right back"), Rule("ty", "Thank you")]
            store.save_rules(expected)
            actual = store.load_rules()
            self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
