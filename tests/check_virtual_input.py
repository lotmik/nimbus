"""End-to-end check with virtual keyboards; run it by hand.

Both virtual keyboards are grabbed, so nothing reaches the desktop. The real
keyboard is never read. Failing cases print their number, never private rules.

    PYTHONPATH=src python3 tests/check_virtual_input.py [--own-rules]
"""
from __future__ import annotations

import fcntl
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch

from nimbus.features.backend import service as service_module
from nimbus.features.backend.input_sources import FixedSource, InputSources
from nimbus.features.backend.keycodes import *  # noqa: F403
from nimbus.features.backend.layout import EVDEV_OFFSET, Composer, KeyboardLayout, Stroke, _xkb
from nimbus.features.backend.linux_input import LED_CAPSL, EventDevice, KeyboardDevice
from nimbus.features.backend.uinput import UInputKeyboard
from nimbus.features.rules.models import Rule
from nimbus.features.rules.store import RuleStore


class FakeSource(FixedSource):
    """Switching is seen by the decoder below and not by the desktop."""

    def __init__(self) -> None:
        super().__init__(["de", "ru"], ("lv3:ralt_switch",))

    def can_switch(self) -> bool:
        return True

    def switch(self, index: int, keyboard: UInputKeyboard) -> None:
        keyboard.switch_input_source(index)


class FakeSources(InputSources):
    def refresh(self) -> None:
        if not isinstance(self._source, FakeSource):
            self._source = FakeSource()

    @property
    def names(self) -> list[str]:
        return self._source._names


def event_node(keyboard: UInputKeyboard) -> Path:
    raw = fcntl.ioctl(keyboard._fd, 0x80000000 | (64 << 16) | 0x552C, bytes(64))
    base = Path("/sys/devices/virtual/input") / raw.split(b"\0")[0].decode()
    return Path("/dev/input") / next(base.glob("event*")).name


def grabbed(keyboard: UInputKeyboard, name: str) -> EventDevice:
    device = EventDevice(KeyboardDevice(event_node(keyboard), name))
    for _attempt in range(50):
        try:
            device.open()
            break
        except RuntimeError:
            time.sleep(0.05)
    device.grab()
    return device


class Screen:
    """Turns the output key events into text like an application would."""

    def __init__(self, sources: FakeSources) -> None:
        self.sources = sources
        self.states = {
            item.source: _xkb().xkb_state_new(item._keymap) for item in sources.layouts()
        }
        self.composer = Composer()
        self.text = ""
        self.hex: str | None = None
        self.down: set[int] = set()
        self.caps = False

    def feed(self, code: int, value: int) -> None:
        if value == 1:
            self._press(code)
            self.down.add(code)
        elif value == 0:
            self.down.discard(code)
        if value != 2:
            for state in self.states.values():
                _xkb().xkb_state_update_key(state, code + EVDEV_OFFSET, value)
        if code == KEY_CAPSLOCK and value == 1:
            self.caps = not self.caps

    def _press(self, code: int) -> None:
        state = self.states[self.sources.names[0]]
        keysym = _xkb().xkb_state_key_get_one_sym(state, code + EVDEV_OFFSET)
        point = _xkb().xkb_state_key_get_utf32(state, code + EVDEV_OFFSET)
        if KEY_LEFTMETA in self.down:
            if code == KEY_SPACE:
                self.sources.names.reverse()
        elif {KEY_LEFTCTRL, KEY_LEFTSHIFT} <= self.down and code == KEY_U:
            self.hex = ""
        elif self.hex is not None:
            if code == KEY_SPACE:
                self.text += chr(int(self.hex, 16))
                self.hex = None
            else:
                self.hex += chr(point)
        elif code == KEY_BACKSPACE:
            self.text = self.text[:-1]
        elif code in (KEY_ENTER, KEY_KPENTER):
            self.text += "\n"
        elif code == KEY_TAB:
            self.text += "\t"
        elif not (0xFFE1 <= keysym <= 0xFFEE or 0xFE01 <= keysym <= 0xFE13):
            text = chr(point) if point >= 0x20 else ""
            self.text += self.composer.feed(keysym, text) or ""


def type_like_a_person(keyboard: UInputKeyboard, layout: KeyboardLayout, text: str) -> None:
    for character in text:
        if character == "\n":
            keyboard.tap_key(KEY_ENTER)
        elif character == "\t":
            keyboard.tap_key(KEY_TAB)
        else:
            for stroke in layout.strokes(character) or ():
                keyboard.tap_stroke(stroke)


def main() -> int:
    everything = "".join(map(chr, range(0x21, 0x7F)))
    rules = [
        Rule("@@", "Max.Muster_99+test@example.com"),
        Rule("brb", "Be right back"),
        Rule("mfg", "Viele Grüße,\nJürgen Weiß"),
        Rule("--", "–"),
        Rule("->", "→"),
        Rule("#1", everything),
        Rule("$$", "50 € für „Café“ – ^ ` ´ ~ \\ | é ñ"),
        Rule("ру", "x"),
        Rule("пр", "Привет, a@b.de"),
        Rule("ru!", "Привет мир"),
        Rule("/e", "ok 🎉 fertig"),
        Rule("lang", "Dies ist ein langer Text mit 100% Inhalt. " * 12 + "Ende"),
    ]
    by_trigger = {rule.trigger: rule.replacement for rule in rules}
    cases = [
        (trigger + end, by_trigger[trigger] + end)
        for trigger in by_trigger
        if trigger.isascii()
        for end in " \n\t"
    ]
    cases += [("(@@ ", f"({by_trigger['@@']} "), ("a@@ ", "a@@ ")]
    cases += [("brb. ", "Be right back. "), ("brb, ", "Be right back, ")]
    cases += [(f"brb{end} ", f"Be right back{end} ") for end in "!?:;…"]
    cases += [(text, text) for text in ("brb- ", "brb/ ", "brb# ", "(@@) ")]
    if "--own-rules" in sys.argv:
        rules = RuleStore().load_rules()
        cases = [(r.trigger + end, r.replacement + end) for r in rules for end in " \n\t"]

    with tempfile.TemporaryDirectory() as directory, patch.dict(
        "os.environ", {"XDG_CONFIG_HOME": directory}
    ):
        sources = FakeSources()
        screen = Screen(sources)
        typist = UInputKeyboard(name="Nimbus Check Typist")
        input_device = KeyboardDevice(event_node(typist), "Nimbus Check Typist")
        output = UInputKeyboard(name="Nimbus Check Output")
        reader = grabbed(output, "Nimbus Check Output")
        store = RuleStore()
        store.save_rules(rules)
        service = service_module.NimbusBackendService(store)
        service._sources = sources
        service._keyboard = output
        service._led = lambda number: number == LED_CAPSL and screen.caps
        with patch.object(service_module, "keyboard_devices", lambda: [input_device]):
            service._refresh_devices()
            assert service._devices, "typist keyboard was not grabbed"
            threading.Thread(target=service._event_loop, daemon=True).start()
            last_event = [time.monotonic()]

            def read_output() -> None:
                while True:
                    try:
                        events = reader.read_events()
                    except OSError:
                        return  # The check is over.
                    for event in events:
                        if event.event_type == EV_KEY:
                            last_event[0] = time.monotonic()
                            screen.feed(event.code, event.value)
                    time.sleep(0.001)

            threading.Thread(target=read_output, daemon=True).start()

            def settle() -> str:
                last_event[0] = time.monotonic()
                while time.monotonic() - last_event[0] < 0.2:
                    time.sleep(0.01)
                text, screen.text = screen.text, ""
                return text

            failures = 0

            def check(label: str, expected: str) -> None:
                nonlocal failures
                actual = settle()
                good = actual == expected and not screen.down and sources.names[0] == "de"
                failures += not good
                print(f"{'ok  ' if good else 'FAIL'} {label}")

            german = sources.layouts()[0]
            for number, (typed, expected) in enumerate(cases):
                type_like_a_person(typist, german, typed)
                check(f"case {number}", expected)

            if "--own-rules" not in sys.argv:
                mail = by_trigger["@@"]
                typist.press_key(KEY_RIGHTALT)
                typist.tap_key(KEY_Q)
                typist.tap_key(KEY_Q)
                typist.tap_key(KEY_SPACE)
                typist.release_key(KEY_RIGHTALT)
                check("AltGr still held at Space", mail + " ")
                typist.tap_key(KEY_CAPSLOCK)
                typist.tap_stroke(Stroke(KEY_Q, altgr=True))
                typist.tap_stroke(Stroke(KEY_Q, altgr=True))
                typist.tap_key(KEY_SPACE)
                typist.tap_key(KEY_CAPSLOCK)
                check("Caps Lock on", mail + " ")
                typist.press_key(KEY_LEFTCTRL)
                typist.tap_key(KEY_LEFT)
                typist.release_key(KEY_LEFTCTRL)
                type_like_a_person(typist, german, "Hallo Welt ")
                check("normal typing unchanged", "Hallo Welt ")
            service._running = False
            time.sleep(1.2)
            service._close()
            typist.close()
    print(f"{failures} failures")
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
