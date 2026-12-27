from __future__ import annotations

import unittest
from pathlib import Path
from unittest.mock import patch

from nimbus.features.backend.linux_input import KeyboardDevice, keyboard_devices


DEVICE_PAYLOAD = """
I: Bus=0011 Vendor=0001 Product=0001 Version=ab83
N: Name="AT Translated Set 2 keyboard"
H: Handlers=sysrq kbd leds event2
B: EV=120013
B: KEY=402000007 ff803078f800d001 feffffdfffcfffff fffffffffffffffe

I: Bus=0003 Vendor=4e42 Product=0001 Version=0001
N: Name="Nimbus Virtual Keyboard"
H: Handlers=sysrq kbd event20
B: EV=120013
B: KEY=ffffffffffffffff fffffffffffffffe

I: Bus=0018 Vendor=04f3 Product=31c0 Version=0100
N: Name="Touchpad"
H: Handlers=mouse0 event7
B: EV=17
"""


class LinuxInputTest(unittest.TestCase):
    def test_keyboard_devices_excludes_virtual_nimbus_keyboard(self) -> None:
        with patch(
            "nimbus.features.backend.linux_input._input_device_blocks",
            return_value=[block for block in DEVICE_PAYLOAD.split("\n\n") if block.strip()],
        ):
            self.assertEqual(
                keyboard_devices(),
                [KeyboardDevice(Path("/dev/input/event2"), "AT Translated Set 2 keyboard")],
            )


if __name__ == "__main__":
    unittest.main()
