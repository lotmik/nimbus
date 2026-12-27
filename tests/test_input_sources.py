from __future__ import annotations

import unittest

from nimbus.features.backend.input_sources import (
    FixedSource,
    InputSources,
    PlasmaSource,
    X11Source,
    combine,
)


class InputSourcesTest(unittest.TestCase):
    def test_combine_layouts_and_variants(self) -> None:
        self.assertEqual(combine("de, us", ",intl"), ["de", "us+intl"])
        self.assertEqual(combine("", ""), [])

    def test_plasma_config(self) -> None:
        text = "[Layout]\nLayoutList=de,ru\nOptions=caps:escape\nUse=true\nVariantList=nodeadkeys,\n"
        self.assertEqual(
            PlasmaSource.parse(text), (["de+nodeadkeys", "ru"], ("caps:escape",))
        )
        self.assertEqual(PlasmaSource.parse("[Layout]\nLayoutList=de\n"), ([], ()))

    def test_setxkbmap_output(self) -> None:
        text = "rules:      evdev\nmodel:      pc105\nlayout:     us,de\nvariant:    ,neo\noptions:    grp:alt_shift_toggle\n"
        self.assertEqual(
            X11Source.parse(text), (["us", "de+neo"], ("grp:alt_shift_toggle",))
        )

    def test_active_layout_comes_first(self) -> None:
        sources = InputSources.__new__(InputSources)
        sources._override = tuple
        sources._layouts = {}
        sources._system = FixedSource([])
        sources._source = FixedSource(["us", "de", "does-not-exist"])
        sources._source.read = lambda: (["us", "de", "does-not-exist"], 1, ())
        self.assertEqual([item.source for item in sources.layouts()], ["de", "us"])
        sources._override = lambda: ("fr",)
        self.assertEqual(sources.active().source, "fr")


if __name__ == "__main__":
    unittest.main()
