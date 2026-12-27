from __future__ import annotations

import unittest

from nimbus.features.rules.models import Rule
from nimbus.features.rules.runtime import ReplacementRuntime


RULES = [Rule(t, f"<{t}>") for t in ("brb", "@@", "@@@", "--", "->", "...", ":)")]


def type_into(runtime: ReplacementRuntime, text: str) -> list[str]:
    found = []
    for char in text:
        match = runtime.on_whitespace() if char.isspace() else runtime.push_text(char)
        if match:
            found.append(match.trigger)
    return found


class ReplacementRuntimeTest(unittest.TestCase):
    def test_matches(self) -> None:
        cases = {
            "brb ": ["brb"],
            "brb brb ": ["brb", "brb"],
            "brb  ": ["brb"],
            "brb.": ["brb"],
            "brb,": ["brb"],
            "brb!": ["brb"],
            "brb?": ["brb"],
            "brb:": ["brb"],
            "brb;": ["brb"],
            "brb…": ["brb"],
            "brb?!": ["brb"],
            "(brb ": ["brb"],
            "(brb.": ["brb"],
            "@@ ": ["@@"],
            "@@@ ": ["@@@"],
            "(@@ ": ["@@"],
            "-- ": ["--"],
            "-> ": ["->"],
            "... ": ["..."],
            ":) ": [":)"],
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(type_into(ReplacementRuntime(RULES), text), expected)

    def test_does_not_match_inside_larger_words(self) -> None:
        for text in ("xxbrb ", "brbx ", "user@@ ", "@@@@ ", "--- ", ".... ", "brb", "brb- ", "brb/ ", "brb# ", "brb@ ", "(brb) ", '"brb" '):
            with self.subTest(text=text):
                self.assertEqual(type_into(ReplacementRuntime(RULES), text), [])

    def test_backspace_updates_buffer(self) -> None:
        runtime = ReplacementRuntime(RULES)
        type_into(runtime, "brx")
        runtime.push_backspace()
        self.assertEqual(type_into(runtime, "b "), ["brb"])


if __name__ == "__main__":
    unittest.main()
