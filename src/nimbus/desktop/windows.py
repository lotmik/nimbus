"""Reads and types on Windows with a low-level keyboard hook and SendInput."""
from __future__ import annotations

import ctypes
import sys
import threading
from ctypes import wintypes

from nimbus.desktop.typing_state import (
    DeadKeys,
    TypingState,
    normalize_newlines,
    utf16_units,
)
from nimbus.features.rules.runtime import ReplacementMatch

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WH_KEYBOARD_LL = 13
WM_QUIT = 0x0012
WM_KEYDOWN = 0x0100
WM_SYSKEYDOWN = 0x0104
WM_TIMER = 0x0113
WM_CHAR = 0x0102
LLKHF_EXTENDED = 0x01

VK_BACK, VK_TAB, VK_RETURN, VK_SPACE = 0x08, 0x09, 0x0D, 0x20
VK_SHIFT, VK_CONTROL, VK_MENU, VK_CAPITAL = 0x10, 0x11, 0x12, 0x14
VK_LWIN, VK_RWIN, VK_NUMLOCK, VK_SCROLL = 0x5B, 0x5C, 0x90, 0x91
VK_LSHIFT, VK_RSHIFT, VK_LCONTROL, VK_RCONTROL, VK_LMENU, VK_RMENU = range(0xA0, 0xA6)
VK_PACKET = 0xE7
MOUSE_BUTTONS = (0x01, 0x02, 0x04)
WHITESPACE = (VK_SPACE, VK_RETURN, VK_TAB)
WHITESPACE_TEXT = {VK_SPACE: " ", VK_RETURN: "\r", VK_TAB: "\t"}
MODIFIERS = {
    VK_SHIFT, VK_CONTROL, VK_MENU, VK_CAPITAL, VK_LWIN, VK_RWIN, VK_NUMLOCK,
    VK_SCROLL, VK_LSHIFT, VK_RSHIFT, VK_LCONTROL, VK_RCONTROL, VK_LMENU, VK_RMENU,
}  # fmt: skip
# Chinese, Japanese and Korean: an input method sits between the keys and the text.
INPUT_METHOD_LANGUAGES = {0x04, 0x11, 0x12}
# The editor of Windows 11 Notepad. It loses characters that are typed faster
# than it reads them, so it gets each one as a message instead.
# Keys sent to it can also lose their Shift, so the completing one goes this way too.
MESSAGE_WINDOWS = {"RichEditD2DPT"}

INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x1
KEYEVENTF_KEYUP = 0x2
KEYEVENTF_UNICODE = 0x4
TO_UNICODE_KEEP_STATE = 0x4

# Marks the keys Nimbus types, so that the hook leaves them alone.
OWN_INPUT = 0x4E494D42

# Windows silently drops a hook that once answered too slowly.
REINSTALL_MILLISECONDS = 60_000


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class MOUSEINPUT(ctypes.Structure):  # Only here to give INPUT its full size.
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("data",)
    _fields_ = [("type", wintypes.DWORD), ("data", INPUTUNION)]


class GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND),
        ("hwndFocus", wintypes.HWND),
        ("hwndCapture", wintypes.HWND),
        ("hwndMenuOwner", wintypes.HWND),
        ("hwndMoveSize", wintypes.HWND),
        ("hwndCaret", wintypes.HWND),
        ("rcCaret", wintypes.RECT),
    ]


LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

user32.SetWindowsHookExW.argtypes = [
    ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD,
]  # fmt: skip
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.CallNextHookEx.argtypes = [
    wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM,
]  # fmt: skip
user32.CallNextHookEx.restype = LRESULT
user32.SendInput.argtypes = [wintypes.UINT, ctypes.c_void_p, ctypes.c_int]
user32.SendInput.restype = wintypes.UINT
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetKeyState.argtypes = [ctypes.c_int]
user32.GetKeyState.restype = ctypes.c_short
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
user32.PostMessageW.argtypes = [
    wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
]  # fmt: skip
user32.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(GUITHREADINFO)]
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetKeyboardLayout.argtypes = [wintypes.DWORD]
user32.GetKeyboardLayout.restype = ctypes.c_void_p
user32.ToUnicodeEx.argtypes = [
    wintypes.UINT, wintypes.UINT, ctypes.c_char_p, wintypes.LPWSTR,
    ctypes.c_int, wintypes.UINT, ctypes.c_void_p,
]  # fmt: skip
user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
user32.SetTimer.argtypes = [
    wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p,
]  # fmt: skip
user32.GetMessageW.argtypes = [
    ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT,
]  # fmt: skip
user32.PostThreadMessageW.argtypes = [
    wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
]  # fmt: skip
kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE


class KeyboardHook:
    def __init__(self, state: TypingState) -> None:
        self._state = state
        self._dead_keys = DeadKeys()
        self._window: tuple[int | None, int | None] = (None, None)
        self._procedure = HOOKPROC(self._on_event)
        self._hook: int | None = None
        self._thread: threading.Thread | None = None
        self._thread_id = 0

    @property
    def running(self) -> bool:
        return self._hook is not None

    def start(self) -> bool:
        """Start in a thread of its own, so that a busy window cannot delay typing."""
        if self._thread is None or not self._thread.is_alive():
            ready = threading.Event()
            self._thread = threading.Thread(
                target=self._run, args=(ready,), name="keyboard", daemon=True
            )
            self._thread.start()
            ready.wait(5)
        return self.running

    def stop(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
            self._thread.join(2)

    def _run(self, ready: threading.Event) -> None:
        self._thread_id = kernel32.GetCurrentThreadId()
        self._install()
        ready.set()
        user32.SetTimer(None, 0, REINSTALL_MILLISECONDS, None)
        message = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
            if message.message == WM_TIMER:
                self._install()
        self._uninstall()

    def _install(self) -> None:
        self._uninstall()
        module = kernel32.GetModuleHandleW(None)
        self._hook = user32.SetWindowsHookExW(
            WH_KEYBOARD_LL, self._procedure, module, 0
        )

    def _uninstall(self) -> None:
        if self._hook is not None:
            user32.UnhookWindowsHookEx(self._hook)
            self._hook = None

    def _on_event(self, code: int, message: int, address: int) -> int:
        if code == 0 and message in (WM_KEYDOWN, WM_SYSKEYDOWN):
            event = KBDLLHOOKSTRUCT.from_address(address)
            try:
                if event.dwExtraInfo != OWN_INPUT and self._on_key_down(event):
                    return 1
            except Exception as error:  # A failure must never block the keyboard.
                self._reset()
                print(f"nimbus: {type(error).__name__}", file=sys.stderr or None)
        return user32.CallNextHookEx(None, code, message, address)

    def _on_key_down(self, event: KBDLLHOOKSTRUCT) -> bool:
        """Follow a key press. Returns whether Nimbus sent the key itself."""
        key = event.vkCode
        if not self._state.enabled:
            self._reset()
            return False
        if key in MODIFIERS:
            return False
        window, layout = _focus()
        if _mouse_clicked() or window != self._window:
            self._window = window
            self._reset()
        control, alt = _is_down(VK_CONTROL), _is_down(VK_MENU)
        # Control and Alt together are AltGr, which types characters.
        if _is_down(VK_LWIN) or _is_down(VK_RWIN) or control != alt:
            self._reset()
            return False
        if key == VK_BACK:
            if self._dead_keys.pending:
                self._dead_keys.reset()
            else:
                self._state.backspace()
            return False
        if key in WHITESPACE and not self._dead_keys.pending:
            match, text = self._state.whitespace(), WHITESPACE_TEXT[key]
        else:
            text = self._text(event, layout, control and alt)
            if text is None:
                self._reset()
                return False
            match = self._state.text(text) if text else None
        if match is None:
            return False
        return self._expand(match, event, text)

    def _text(
        self, event: KBDLLHOOKSTRUCT, layout: int | None, altgr: bool
    ) -> str | None:
        """The characters a key types, "" for a dead key, None for other keys."""
        if event.vkCode == VK_PACKET:  # The touch keyboard sends characters.
            character = chr(event.scanCode & 0xFFFF)
            return None if 0xD800 <= ord(character) <= 0xDFFF else character
        if ((layout or 0) & 0x3FF) in INPUT_METHOD_LANGUAGES:
            return None
        keys = bytearray(256)
        if _is_down(VK_SHIFT):
            keys[VK_SHIFT] = 0x80
        if altgr:
            keys[VK_CONTROL] = keys[VK_MENU] = 0x80
        if user32.GetKeyState(VK_CAPITAL) & 1:
            keys[VK_CAPITAL] = 1
        buffer = ctypes.create_unicode_buffer(8)
        length = user32.ToUnicodeEx(
            event.vkCode,
            event.scanCode,
            bytes(keys),
            buffer,
            len(buffer),
            TO_UNICODE_KEEP_STATE,
            layout,
        )
        if length == 0:
            return None
        text = buffer[: abs(length)] if length > 0 else buffer[0]
        if not text.isprintable():
            return None
        return self._dead_keys.feed(text, is_dead=length < 0)

    def _expand(
        self, match: ReplacementMatch, event: KBDLLHOOKSTRUCT, completing: str
    ) -> bool:
        """Replace the trigger, then press the key that completed it.

        One SendInput call cannot be interrupted by what the user types next.
        Keys that are still held (AltGr right after typing "@") would turn the
        text into shortcuts, so they are lifted for the replacement.
        """
        window = self._window[1]
        if window and _class_name(window) in MESSAGE_WINDOWS:
            return _post(window, match, completing)
        held = [
            key
            for key in (
                VK_RMENU, VK_LMENU, VK_LCONTROL, VK_RCONTROL, VK_LSHIFT, VK_RSHIFT,
            )
            if _is_down(key)
        ]  # fmt: skip
        inputs = [_key(key, up=True) for key in held]
        inputs += _tap(VK_BACK) * len(match.trigger)
        for character in normalize_newlines(match.replacement):
            if character == "\n":  # Shift+Enter, so that chats do not send yet.
                inputs += [_key(VK_LSHIFT), *_tap(VK_RETURN), _key(VK_LSHIFT, up=True)]
            elif character == "\t":
                inputs += _tap(VK_TAB)
            else:
                for unit in utf16_units(character):
                    inputs += [_unicode(unit), _unicode(unit, up=True)]
        late = [
            key
            for key in reversed(held)
            if event.vkCode in WHITESPACE and key not in (VK_LSHIFT, VK_RSHIFT)
        ]
        inputs += [_key(key) for key in reversed(held) if key not in late]
        # Only the press: the release follows when the user lets go of the key.
        inputs.append(_press(event))
        inputs += [_key(key) for key in late]
        return self._send(inputs)

    def _send(self, inputs: list[INPUT]) -> bool:
        array = (INPUT * len(inputs))(*inputs)
        # Without the hook, Windows need not ask Nimbus about every key it sends.
        # A long text would otherwise exceed the time a hook has to answer.
        self._uninstall()
        try:
            sent = user32.SendInput(len(inputs), array, ctypes.sizeof(INPUT))
        finally:
            self._install()
        return sent > 0

    def _reset(self) -> None:
        self._state.reset()
        self._dead_keys.reset()


def _post(window: int, match: ReplacementMatch, completing: str) -> bool:
    """Replace the trigger with messages, then type the completing character."""
    text = normalize_newlines(match.replacement).replace("\n", "\r") + completing
    # This editor ignores Backspace and Enter as characters: they go as keys.
    messages = [_key_message(VK_BACK)] * len(match.trigger)
    messages += [
        _key_message(VK_RETURN) if unit == ord("\r") else (WM_CHAR, unit, 1)
        for unit in utf16_units(text)
    ]
    for message in messages:
        if not user32.PostMessageW(window, *message):
            return False  # Refused: the window of an administrator.
    return True


def _key_message(key: int) -> tuple[int, int, int]:
    return WM_KEYDOWN, key, 1 | user32.MapVirtualKeyW(key, 0) << 16


def _class_name(window: int) -> str:
    name = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(window, name, len(name))
    return name.value


def _focus() -> tuple[tuple[int | None, int | None], int | None]:
    """The window that gets the keys, and its keyboard layout."""
    window = user32.GetForegroundWindow()
    info = GUITHREADINFO(cbSize=ctypes.sizeof(GUITHREADINFO))
    user32.GetGUIThreadInfo(0, ctypes.byref(info))
    thread = user32.GetWindowThreadProcessId(info.hwndFocus or window, None)
    layout = user32.GetKeyboardLayout(thread) or user32.GetKeyboardLayout(0)
    return (window, info.hwndFocus), layout


def _is_down(key: int) -> bool:
    return bool(user32.GetAsyncKeyState(key) & 0x8000)


def _mouse_clicked() -> bool:
    """Whether a button was pressed since the last key. A click moves the cursor."""
    states = [user32.GetAsyncKeyState(button) for button in MOUSE_BUTTONS]
    return any(states)


def _input(key: int, scan: int, flags: int) -> INPUT:
    item = INPUT(type=INPUT_KEYBOARD)
    item.ki = KEYBDINPUT(key, scan, flags, 0, OWN_INPUT)
    return item


def _press(event: KBDLLHOOKSTRUCT) -> INPUT:
    """The key that completed the trigger, pressed again."""
    flags = KEYEVENTF_EXTENDEDKEY if event.flags & LLKHF_EXTENDED else 0
    return _input(event.vkCode, event.scanCode, flags)


def _key(key: int, up: bool = False) -> INPUT:
    flags = KEYEVENTF_KEYUP if up else 0
    if key in (VK_RMENU, VK_RCONTROL):
        flags |= KEYEVENTF_EXTENDEDKEY
    return _input(key, user32.MapVirtualKeyW(key, 0), flags)


def _tap(key: int) -> list[INPUT]:
    return [_key(key), _key(key, up=True)]


def _unicode(unit: int, up: bool = False) -> INPUT:
    return _input(0, unit, KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0))
