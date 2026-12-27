from __future__ import annotations

import signal
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from nimbus.features.backend.keycodes import (
    COMMAND_MODIFIER_KEYS,
    EV_KEY,
    EV_SYN,
    KEY_PRESS,
    KEY_RELEASE,
    KEY_REPEAT,
    KEY_RIGHTALT,
    KEY_BACKSPACE,
    MODIFIER_KEYS,
    RESET_KEYS,
    SHIFT_KEYS,
    WHITESPACE_KEYS,
    KEY_CAPSLOCK,
    ModifierState,
)
from nimbus.features.backend.input_sources import InputSources
from nimbus.features.backend.layout import Composer, is_modifier_keysym
from nimbus.features.backend.linux_input import (
    LED_CAPSL,
    LED_NUML,
    EventDevice,
    InputEvent,
    InputPermissionError,
    KeyboardDevice,
    keyboard_devices,
    seat_belongs_to_user,
    wait_for_events,
)
from nimbus.features.backend.text_typer import TextTyper
from nimbus.features.backend.uinput import UInputKeyboard
from nimbus.features.rules.runtime import ReplacementMatch, ReplacementRuntime
from nimbus.features.rules.store import RuleStore
from nimbus.features.settings import NimbusSettings, SettingsStore

DEVICE_SCAN_SECONDS = 1.0


class NimbusServiceError(RuntimeError):
    pass


@dataclass(slots=True)
class KeyboardState:
    pressed_modifiers: set[int] = field(default_factory=set)
    suppressed_releases: set[int] = field(default_factory=set)
    forwarded_key_presses: set[int] = field(default_factory=set)

    @property
    def modifiers(self) -> ModifierState:
        return ModifierState(
            shift=bool(self.pressed_modifiers & SHIFT_KEYS),
            command=bool(self.pressed_modifiers & COMMAND_MODIFIER_KEYS),
            altgr=KEY_RIGHTALT in self.pressed_modifiers,
        )

    def update_modifier(self, code: int, value: int) -> None:
        if code not in MODIFIER_KEYS:
            return
        if value == KEY_PRESS:
            self.pressed_modifiers.add(code)
        elif value == KEY_RELEASE:
            self.pressed_modifiers.discard(code)

    def track_forwarded_key(self, code: int, value: int) -> None:
        if value == KEY_PRESS:
            self.forwarded_key_presses.add(code)
        elif value == KEY_RELEASE:
            self.forwarded_key_presses.discard(code)

    def pressed_non_modifiers(self) -> set[int]:
        return self.forwarded_key_presses - MODIFIER_KEYS


class NimbusBackendService:
    def __init__(self, store: RuleStore | None = None) -> None:
        self._store = store or RuleStore()
        self._settings_store = SettingsStore()
        self._runtime = ReplacementRuntime(self._store.load_rules())
        self._settings = self._settings_store.load()
        self._rules_mtime = _mtime(self._store.path)
        self._settings_mtime = _mtime(self._settings_store.path)
        self._state = KeyboardState()
        self._devices: list[EventDevice] = []
        self._keyboard: UInputKeyboard | None = None
        self._sources = InputSources(lambda: self._settings.layouts)
        self._composer = Composer()
        self._next_scan = 0.0
        self._running = True

    def run(self) -> None:
        self._install_signal_handlers()
        self._keyboard = UInputKeyboard()
        self._refresh_devices()
        try:
            self._event_loop()
        finally:
            self._close()

    def _event_loop(self) -> None:
        while self._running:
            if time.monotonic() >= self._next_scan:
                if seat_belongs_to_user():
                    self._refresh_devices()
                    self._sources.refresh()
                else:
                    # Never read what another user types.
                    for device in list(self._devices):
                        self._drop_device(device)
                self._next_scan = time.monotonic() + DEVICE_SCAN_SECONDS
            if not self._devices:
                time.sleep(0.2)
                continue
            for device in wait_for_events(self._devices, timeout_seconds=1.0):
                try:
                    events = device.read_events()
                except OSError:
                    self._drop_device(device)
                    continue
                for event in events:
                    self._handle_event(event)

    def _drop_device(self, device: EventDevice) -> None:
        """Let go of a keyboard without leaving keys held down."""
        self._devices.remove(device)
        device.close()
        keyboard = self._require_keyboard()
        for code in sorted(self._state.forwarded_key_presses):
            keyboard.release_key(code)
        self._state = KeyboardState()
        self._reset_token()

    def _handle_event(self, event: InputEvent) -> None:
        self._reload_config_if_changed()
        if event.event_type == EV_SYN:
            self._forward_event(event)
            return
        if event.event_type != EV_KEY:
            return
        if event.value == KEY_REPEAT:
            if event.code in self._state.suppressed_releases:
                return
            if event.code not in MODIFIER_KEYS:
                # The desktop repeats on its own clock, so the count is unknown.
                self._reset_token()
            self._forward_event(event)
            return
        if event.value == KEY_RELEASE and event.code in self._state.suppressed_releases:
            self._state.suppressed_releases.discard(event.code)
            self._state.update_modifier(event.code, event.value)
            return
        if event.value == KEY_RELEASE:
            self._state.update_modifier(event.code, event.value)
            self._forward_event(event)
            return
        self._handle_key_press(event)

    def _handle_key_press(self, event: InputEvent) -> None:
        self._state.update_modifier(event.code, event.value)
        if not self._settings.enabled:
            self._reset_token()
            self._forward_event(event)
            return
        modifiers = self._state.modifiers
        layout = self._sources.active()
        is_command = modifiers.command or (modifiers.altgr and not layout.has_altgr)
        if is_command or event.code in RESET_KEYS:
            self._reset_token()
            self._forward_event(event)
            return
        if event.code in WHITESPACE_KEYS and not self._composer.composing:
            self._finish_key(event, self._runtime.on_whitespace())
            return
        if event.code == KEY_BACKSPACE:
            if self._composer.composing:
                self._composer.reset()
            else:
                self._runtime.push_backspace()
            self._forward_event(event)
            return
        keysym, plain_text = layout.lookup(
            event.code,
            shift=modifiers.shift,
            altgr=modifiers.altgr,
            caps=self._led(LED_CAPSL),
            num=self._led(LED_NUML),
        )
        if is_modifier_keysym(keysym):
            self._forward_event(event)
            return
        text = self._composer.feed(keysym, plain_text)
        if text is None:
            self._reset_token()
            self._forward_event(event)
            return
        self._finish_key(event, self._runtime.push_text(text) if text else None)

    def _finish_key(self, event: InputEvent, match: ReplacementMatch | None) -> None:
        if match is None:
            self._forward_event(event)
            return
        self._state.suppressed_releases.add(event.code)
        self._expand(match.trigger, match.replacement, event.code)

    def _expand(self, trigger: str, replacement: str, final_key: int) -> None:
        """Replace the trigger, then send the key that completed it.

        Keys and locks that are still held (AltGr right after typing "@") would
        change every typed character, so they are lifted for the replacement.
        """
        keyboard = self._require_keyboard()
        self._release_pressed_non_modifiers(keyboard)
        held = sorted(self._state.pressed_modifiers)
        for code in held:
            keyboard.release_key(code)
        caps_lock = self._led(LED_CAPSL)
        if caps_lock:
            keyboard.tap_key(KEY_CAPSLOCK)
        keyboard.backspace(len(trigger))
        self._type_text(replacement)
        if caps_lock:
            keyboard.tap_key(KEY_CAPSLOCK)
        late = [
            code
            for code in held
            if final_key in WHITESPACE_KEYS and code not in SHIFT_KEYS
        ]
        for code in held:
            if code not in late:
                keyboard.press_key(code)
        keyboard.tap_key(final_key)
        for code in late:
            keyboard.press_key(code)

    def _type_text(self, text: str) -> None:
        TextTyper(self._require_keyboard(), self._sources).type_text(text)

    def _led(self, number: int) -> bool:
        for device in self._devices:
            try:
                if device.led(number):
                    return True
            except OSError:
                continue
        return False

    def _reset_token(self) -> None:
        self._runtime.reset()
        self._composer.reset()

    def _release_pressed_non_modifiers(self, keyboard: UInputKeyboard) -> None:
        pressed_keys = self._state.pressed_non_modifiers()
        for code in sorted(pressed_keys):
            keyboard.release_key(code)
        self._state.suppressed_releases.update(pressed_keys)
        self._state.forwarded_key_presses.difference_update(pressed_keys)

    def _forward_event(self, event: InputEvent) -> None:
        keyboard = self._require_keyboard()
        keyboard.forward_event(event.event_type, event.code, event.value)
        if event.event_type == EV_KEY:
            self._state.track_forwarded_key(event.code, event.value)

    def _refresh_devices(self) -> None:
        current_paths = {device.device.path for device in self._devices}
        for keyboard_device in keyboard_devices():
            if keyboard_device.path in current_paths:
                continue
            self._open_and_grab_device(keyboard_device)

    def _open_and_grab_device(self, keyboard_device: KeyboardDevice) -> None:
        device = EventDevice(keyboard_device)
        try:
            device.open()
            if device.has_pressed_keys():
                # Grabbing now would leave that key stuck. Retry on the next scan.
                device.close()
                return
            device.grab()
        except InputPermissionError:
            raise
        except OSError:
            device.close()
            return
        self._devices.append(device)

    def _close(self) -> None:
        for device in self._devices:
            device.close()
        if self._keyboard is not None:
            self._keyboard.close()
            self._keyboard = None

    def _require_keyboard(self) -> UInputKeyboard:
        if self._keyboard is None:
            raise NimbusServiceError("Nimbus virtual keyboard is not initialized.")
        return self._keyboard

    def _install_signal_handlers(self) -> None:
        signal.signal(signal.SIGINT, self._request_stop)
        signal.signal(signal.SIGTERM, self._request_stop)

    def _request_stop(self, _signum: int, _frame: object) -> None:
        self._running = False

    def _reload_config_if_changed(self) -> None:
        rules_mtime = _mtime(self._store.path)
        settings_mtime = _mtime(self._settings_store.path)
        if rules_mtime != self._rules_mtime:
            self._rules_mtime = rules_mtime
            try:
                self._runtime.update_rules(self._store.load_rules())
            except (ValueError, KeyError) as error:
                print(
                    f"nimbus: keeping previous rules ({type(error).__name__})",
                    file=sys.stderr,
                )
        if settings_mtime != self._settings_mtime:
            self._settings_mtime = settings_mtime
            try:
                self._settings = self._settings_store.load()
            except ValueError as error:
                print(f"nimbus: keeping previous settings ({error})", file=sys.stderr)
            self._runtime.reset()


def run_service() -> int:
    try:
        NimbusBackendService().run()
    except InputPermissionError as error:
        raise NimbusServiceError(
            f"{error} Restart the computer to apply the keyboard permissions."
        ) from error
    return 0


def _mtime(path: Path) -> float | None:
    try:
        return path.stat().st_mtime
    except FileNotFoundError:
        return None
