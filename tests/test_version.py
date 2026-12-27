"""Every place that names the current version has to agree."""
import re
import unittest
from pathlib import Path

from nimbus import __version__

ROOT = Path(__file__).resolve().parents[1]


class VersionTest(unittest.TestCase):
    def test_places_that_name_the_version(self) -> None:
        # The badge has a fixed version, because the badge that asks GitHub often fails.
        for name, pattern in {
            "README.md": r"badge/release-v([\d.]+)-",
            "CHANGELOG.md": r"(?m)^## ([\d.]+) ",
            "data/io.github.lotmik.Nimbus.metainfo.xml": r'<release version="([\d.]+)"',
        }.items():
            with self.subTest(name):
                match = re.search(pattern, (ROOT / name).read_text(encoding="utf-8"))
                self.assertEqual(match and match[1], __version__)


if __name__ == "__main__":
    unittest.main()
