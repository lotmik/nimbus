#!/bin/sh
# Apply the keyboard permissions now, so no restart is needed.
modprobe uinput 2>/dev/null || true
if command -v udevadm >/dev/null 2>&1; then
    udevadm control --reload 2>/dev/null || true
    udevadm trigger --subsystem-match=input --subsystem-match=misc 2>/dev/null || true
fi
exit 0
