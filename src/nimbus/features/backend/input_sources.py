"""Finds the configured keyboard layouts and the active one.

GNOME, KDE Plasma and X11 each have their own source. Elsewhere the system-wide
layout is used, unless "layouts" is set in settings.json.
"""
from __future__ import annotations

import configparser
import ctypes
import os
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from gi.repository import Gio, GLib

from nimbus.features.backend.layout import KeyboardLayout
from nimbus.features.backend.uinput import UInputKeyboard
from nimbus.paths import config_home

SWITCH_TIMEOUT_SECONDS = 1.0
DETECT_INTERVAL_SECONDS = 10.0
DBUS_TIMEOUT_MS = 100
GNOME_DESKTOPS = {"GNOME", "UNITY", "PANTHEON", "BUDGIE"}
XKB_USE_CORE_KEYBOARD = 0x0100

Names = list[str]
Options = tuple[str, ...]


def combine(layouts: str, variants: str) -> Names:
    """Join "de,us" and ",intl" into ["de", "us+intl"]."""
    variant_list = variants.split(",")
    names = []
    for index, layout in enumerate(layouts.split(",")):
        variant = variant_list[index].strip() if index < len(variant_list) else ""
        if layout.strip():
            names.append(layout.strip() + (f"+{variant}" if variant else ""))
    return names


def split_options(options: str) -> Options:
    return tuple(item.strip() for item in options.split(",") if item.strip())


class FixedSource:
    """Layouts that cannot be switched by Nimbus. The first one is used."""

    def __init__(self, names: Names, options: Options = ()) -> None:
        self._names = names
        self._options = options

    def read(self) -> tuple[Names, int, Options]:
        return self._names, 0, self._options

    def can_switch(self) -> bool:
        return False

    def switch(self, index: int, keyboard: UInputKeyboard) -> None:
        raise NotImplementedError


class GnomeSource(FixedSource):
    SCHEMA = "org.gnome.desktop.input-sources"

    def __init__(self) -> None:
        self._settings = Gio.Settings.new(self.SCHEMA)
        self._bindings = Gio.Settings.new("org.gnome.desktop.wm.keybindings")

    @classmethod
    def available(cls) -> bool:
        schemas = Gio.SettingsSchemaSource.get_default()
        return schemas is not None and schemas.lookup(cls.SCHEMA, True) is not None

    def read(self) -> tuple[Names, int, Options]:
        """Most recently used first, which puts the active layout at index 0."""
        configured = self._settings.get_value("sources").unpack()
        recent = self._settings.get_value("mru-sources").unpack()
        ordered = [source for source in recent if source in configured]
        ordered += [source for source in configured if source not in ordered]
        names = [name for kind, name in ordered if kind == "xkb"]
        return names, 0, tuple(self._settings.get_strv("xkb-options"))

    def can_switch(self) -> bool:
        return "<Super>space" in self._bindings.get_strv("switch-input-source")

    def switch(self, index: int, keyboard: UInputKeyboard) -> None:
        keyboard.switch_input_source(index)


class PlasmaSource(FixedSource):
    def __init__(self, bus: Gio.DBusConnection) -> None:
        self._bus = bus
        self._path = config_home() / "kxkbrc"
        self._mtime: float | None = None
        self._names, self._options = [], ()

    @staticmethod
    def parse(text: str) -> tuple[Names, Options]:
        parser = configparser.ConfigParser(interpolation=None, strict=False)
        parser.read_string(text)
        if not parser.has_section("Layout"):
            return [], ()
        section = parser["Layout"]
        names = combine(section.get("LayoutList", ""), section.get("VariantList", ""))
        if not section.getboolean("Use", fallback=False):
            names = []
        return names, split_options(section.get("Options", ""))

    def read(self) -> tuple[Names, int, Options]:
        try:
            mtime = self._path.stat().st_mtime
            if mtime != self._mtime:
                self._names, self._options = self.parse(
                    self._path.read_text(encoding="utf-8")
                )
                self._mtime = mtime
        except (OSError, ValueError, configparser.Error):
            self._names, self._options = [], ()
        if len(self._names) < 2:
            return self._names, 0, self._options
        try:
            index = self._call("getLayout", None)
        except GLib.Error:
            index = 0
        return self._names, index, self._options

    def can_switch(self) -> bool:
        return True

    def switch(self, index: int, keyboard: UInputKeyboard) -> None:
        try:
            self._call("setLayout", GLib.Variant("(u)", (index,)))
        except GLib.Error:
            pass  # The caller notices that the layout did not change.

    def _call(self, method: str, arguments: GLib.Variant | None) -> int:
        reply = self._bus.call_sync(
            "org.kde.keyboard",
            "/Layouts",
            "org.kde.KeyboardLayouts",
            method,
            arguments,
            None,
            Gio.DBusCallFlags.NO_AUTO_START,
            DBUS_TIMEOUT_MS,
            None,
        )
        return int(reply.unpack()[0])


class X11Source(FixedSource):
    def __init__(self, display: str, environment: dict[str, str]) -> None:
        if "XAUTHORITY" in environment:
            os.environ["XAUTHORITY"] = environment["XAUTHORITY"]
        self._x11 = ctypes.CDLL("libX11.so.6")
        self._x11.XOpenDisplay.restype = ctypes.c_void_p
        self._x11.XOpenDisplay.argtypes = [ctypes.c_char_p]
        self._x11.XkbGetState.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_void_p,
        ]
        self._x11.XkbLockGroup.argtypes = [
            ctypes.c_void_p,
            ctypes.c_uint,
            ctypes.c_uint,
        ]
        self._x11.XFlush.argtypes = [ctypes.c_void_p]
        self._display = self._x11.XOpenDisplay(display.encode())
        if not self._display:
            raise OSError("Nimbus cannot connect to the X11 display.")
        self._command = ["setxkbmap", "-display", display, "-query"]
        self.refresh()

    def refresh(self) -> None:
        output = subprocess.run(
            self._command, capture_output=True, text=True, timeout=2, check=True
        ).stdout
        self._names, self._options = self.parse(output)

    @staticmethod
    def parse(output: str) -> tuple[Names, Options]:
        values = {}
        for line in output.splitlines():
            key, _, value = line.partition(":")
            values[key.strip()] = value.strip()
        names = combine(values.get("layout", ""), values.get("variant", ""))
        return names, split_options(values.get("options", ""))

    def read(self) -> tuple[Names, int, Options]:
        state = ctypes.create_string_buffer(64)
        self._x11.XkbGetState(self._display, XKB_USE_CORE_KEYBOARD, state)
        return self._names, state.raw[0], self._options

    def can_switch(self) -> bool:
        return True

    def switch(self, index: int, keyboard: UInputKeyboard) -> None:
        self._x11.XkbLockGroup(self._display, XKB_USE_CORE_KEYBOARD, index)
        self._x11.XFlush(self._display)


def system_source() -> FixedSource:
    """The layout from localectl, which every systemd distribution has."""
    try:
        proxy = Gio.DBusProxy.new_for_bus_sync(
            Gio.BusType.SYSTEM,
            Gio.DBusProxyFlags.NONE,
            None,
            "org.freedesktop.locale1",
            "/org/freedesktop/locale1",
            "org.freedesktop.locale1",
            None,
        )
    except GLib.Error:
        return FixedSource([])

    def value(name: str) -> str:
        found = proxy.get_cached_property(name)
        return found.unpack() if found is not None else ""

    return FixedSource(
        combine(value("X11Layout"), value("X11Variant")),
        split_options(value("X11Options")),
    )


def session_environment() -> dict[str, str]:
    """The desktop's variables. The service may have started before the desktop."""
    environment = dict(os.environ)
    try:
        output = subprocess.run(
            ["systemctl", "--user", "show-environment"],
            capture_output=True,
            text=True,
            timeout=2,
        ).stdout
    except (OSError, subprocess.TimeoutExpired):
        return environment
    for line in output.splitlines():
        key, separator, value = line.partition("=")
        if separator:
            environment[key] = value
    return environment


def detect_source(environment: dict[str, str]) -> FixedSource:
    desktops = {
        item.upper() for item in environment.get("XDG_CURRENT_DESKTOP", "").split(":")
    }
    if desktops & GNOME_DESKTOPS and GnomeSource.available():
        return GnomeSource()
    if "KDE" in desktops:
        try:
            return PlasmaSource(Gio.bus_get_sync(Gio.BusType.SESSION, None))
        except GLib.Error:
            return system_source()
    display = environment.get("DISPLAY")
    if display and not environment.get("WAYLAND_DISPLAY"):
        try:
            return X11Source(display, environment)
        except (OSError, subprocess.SubprocessError):
            return system_source()
    return system_source()


class InputSources:
    def __init__(self, override: Callable[[], tuple[str, ...]] = tuple) -> None:
        self._override = override
        self._layouts: dict[tuple[str, Options], KeyboardLayout | None] = {}
        self._source: FixedSource = FixedSource([])
        self._system = FixedSource([])
        self._session: tuple[str | None, ...] | None = None
        self._next_detection = 0.0
        self.refresh()

    def refresh(self) -> None:
        """Follow desktop changes. Called between keystrokes, not during them."""
        if time.monotonic() < self._next_detection:
            return
        self._next_detection = time.monotonic() + DETECT_INTERVAL_SECONDS
        environment = session_environment()
        session = tuple(
            environment.get(name)
            for name in ("XDG_CURRENT_DESKTOP", "DISPLAY", "WAYLAND_DISPLAY")
        )
        if session != self._session:
            self._session = session
            self._system = system_source()
            self._source = detect_source(environment)
        elif isinstance(self._source, X11Source):
            try:
                self._source.refresh()
            except (OSError, subprocess.SubprocessError):
                pass

    def layouts(self) -> list[KeyboardLayout]:
        """All usable layouts, the active one first."""
        return [layout for _index, layout in self._ordered()]

    def active(self) -> KeyboardLayout:
        return self.layouts()[0]

    def can_switch(self) -> bool:
        return not self._override() and self._source.can_switch()

    def switch_to(self, target: KeyboardLayout, keyboard: UInputKeyboard) -> bool:
        for index, layout in self._ordered():
            if layout is target:
                break
        else:
            return False
        self._source.switch(index, keyboard)
        deadline = time.monotonic() + SWITCH_TIMEOUT_SECONDS
        while time.monotonic() < deadline:
            if self.active() is target:
                time.sleep(0.05)
                return True
            time.sleep(0.01)
        return False

    def _ordered(self) -> list[tuple[int, KeyboardLayout]]:
        override = self._override()
        if override:
            names, active, options = list(override), 0, ()
        else:
            names, active, options = self._source.read()
            if not names:
                names, active, options = self._system.read()
        found = [
            (index, layout)
            for index, name in enumerate(names)
            if (layout := self._layout(name, options)) is not None
        ]
        found.sort(key=lambda item: item[0] != active)
        if not found:
            fallback = self._layout("us", ())
            assert fallback is not None
            return [(0, fallback)]
        return found

    def _layout(self, name: str, options: Options) -> KeyboardLayout | None:
        key = (name, options)
        if key not in self._layouts:
            try:
                self._layouts[key] = KeyboardLayout(name, options)
            except ValueError:
                self._layouts[key] = None
        return self._layouts[key]
