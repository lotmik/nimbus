"""Types into real apps on Windows while Nimbus runs, and checks the text.

Meant for a throwaway machine such as a CI runner: it replaces the Nimbus rules
and takes over the keyboard.

    python tests/check_desktop.py PATH_TO_NIMBUS|source [screenshot folder]
"""
from __future__ import annotations

import atexit
import ctypes
import faulthandler
import http.server
import json
import os
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(line_buffering=True)  # type: ignore[union-attr]

from nimbus.features.rules.models import Rule  # noqa: E402
from nimbus.features.rules.store import RuleStore  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER = ROOT / "packaging" / "desktop" / "launch.py"
MAIL = "jane.doe@example.com"
LONG = " ".join(f"word{number}" for number in range(400))
MIXED = "Grüße 😀 → 日本 €"
RULES = [
    Rule("@@", MAIL),
    Rule("omw", "On my way!"),
    Rule("addr", "Jane Doe\n12 Example Street"),
    Rule("mix", MIXED),
    Rule("long", LONG),
    Rule("CAPS", "caps lock works"),
    Rule("é", "accent works"),
]
# "<" is Backspace, "\n" is Enter. The page shows Enter as ⏎ and Tab as ⇥.
CASES = [
    ("space", "@@ ", f"{MAIL} "),
    ("enter", "@@\n", f"{MAIL}⏎"),
    ("tab", "@@\t", f"{MAIL}⇥"),
    ("punctuation", "omw.", "On my way!."),
    ("line break without sending", "addr ", "Jane Doe\n12 Example Street "),
    ("emoji and other scripts", "mix ", f"{MIXED} "),
    ("long text", "long ", f"{LONG} "),
    ("inside a word", "xomw omwx ", "xomw omwx "),
    ("corrected typo", "omx<w ", "On my way! "),
    ("several in a row", "omw omw omw ", "On my way! " * 3),
    ("comma", "hi (omw, ok", "hi (On my way!, ok"),
    ("question and exclamation mark", "omw? @@! ", f"On my way!? {MAIL}! "),
    ("other symbols", "(omw) omw- ", "(omw) omw- "),
]

PAGE = """<!doctype html><meta charset=utf-8><title>Nimbus test</title>
<textarea autofocus style="width:95vw;height:90vh;font-size:18px"></textarea><script>
const area = document.querySelector('textarea');
let changed = false, sending = false;
const send = async () => {  // One request at a time, always with the newest text.
  changed = true;
  if (sending) return;
  sending = true;
  while (changed) {
    changed = false;
    await fetch('/', {method: 'POST', body: area.value});
  }
  sending = false;
};
area.addEventListener('input', send);
area.addEventListener('keydown', event => {
  const mark = {Enter: '⏎', Tab: '⇥'}[event.key];
  if (!mark || event.shiftKey) return;
  event.preventDefault();
  area.setRangeText(mark, area.selectionStart, area.selectionEnd, 'end');
  send();
});
setInterval(() => area.focus(), 200);
</script>"""


class Page(http.server.BaseHTTPRequestHandler):
    text: str | None = None

    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(PAGE.encode())
        Page.text = ""

    def do_POST(self) -> None:
        size = int(self.headers["Content-Length"])
        Page.text = self.rfile.read(size).decode()
        self.send_response(204)
        self.end_headers()

    def log_message(self, *_args: object) -> None:
        pass


class Server(http.server.ThreadingHTTPServer):
    def server_bind(self) -> None:
        # Without the usual lookup of the host name, which can take seconds.
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class WindowsKeys:
    CODES = {"\n": 0x0D, "\t": 0x09, " ": 0x20, "<": 0x08, ".": 0xBE, ",": 0xBC, "-": 0xBD}
    SHIFTED = {"@": ord("2"), "(": ord("9"), ")": ord("0"), "!": ord("1"), "?": 0xBF}

    def __init__(self) -> None:
        from nimbus.desktop import windows

        self.api = windows

    def event(self, key: int, up: bool) -> None:
        item = self.api._key(key, up)
        item.ki.dwExtraInfo = 0  # Like a real keyboard.
        self.api.user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(item))

    def tap(self, key: int, *held: int) -> None:
        for modifier in held:
            self.event(modifier, False)
        self.event(key, False)
        self.event(key, True)
        for modifier in reversed(held):
            self.event(modifier, True)

    def type(self, text: str) -> None:
        for character in text:
            if character in self.SHIFTED:
                self.tap(self.SHIFTED[character], 0xA0)
            else:
                self.tap(self.CODES.get(character) or ord(character.upper()))
            time.sleep(0.015)

    def clear(self) -> None:
        self.tap(ord("A"), 0xA2)
        self.tap(0x08)

    def click(self) -> None:
        self.api.user32.mouse_event(2, 0, 0, 0, 0)
        self.api.user32.mouse_event(4, 0, 0, 0, 0)

    def front(self, title: str | None, kind: str | None) -> None:
        """Put a window on top. Other programs of a test machine can cover it."""
        user32 = self.api.user32
        user32.FindWindowW.restype = ctypes.c_void_p
        user32.SetWindowPos.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_int,
            ctypes.c_int, ctypes.c_int, ctypes.c_uint,
        ]  # fmt: skip
        self.target = (title, kind)
        window = user32.FindWindowW(kind, title)
        if window and user32.GetForegroundWindow() != window:
            user32.SetWindowPos(window, -1, 0, 0, 900, 650, 0x40)  # Topmost.
            user32.SetCursorPos(400, 300)
            self.click()
            time.sleep(1)

    def covered(self) -> bool:
        title, kind = self.target
        window = self.api.user32.FindWindowW(kind, title)
        return self.api.user32.GetForegroundWindow() != window

    def layout(self, name: str) -> None:
        user32 = self.api.user32
        user32.LoadKeyboardLayoutW.restype = ctypes.c_void_p
        layout = user32.LoadKeyboardLayoutW(name, 1)
        window = user32.GetForegroundWindow()
        user32.PostMessageW(window, 0x50, 0, layout)
        time.sleep(1)

    def caps_lock(self) -> None:
        self.tap(0x14)

    def extra_cases(self) -> list[tuple[str, str]]:
        """Cases that depend on the layout: a name and the expected text."""
        self.layout("00000407")

        def held_altgr() -> None:
            # AltGr is still down when Space completes the trigger.
            self.event(0xA2, False)
            self.event(0xA5, False)
            self.tap(ord("Q"))
            self.tap(ord("Q"))
            self.tap(0x20)
            self.event(0xA5, True)
            self.event(0xA2, True)
            self.type("ok")

        def accent() -> None:
            self.tap(0xDD)  # The dead key ´ on a German keyboard.
            self.type("e ")

        return [
            ("German keyboard, AltGr held", held_altgr, f"{MAIL} ok"),
            ("dead key", accent, "accent works "),
        ]  # type: ignore[return-value]


def browser() -> str:
    paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    return next(path for path in paths if Path(path).exists())


def read_editor() -> str:
    """The text in Notepad."""
    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = ctypes.c_void_p
    user32.SendMessageW.argtypes = [
        ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p,
    ]  # fmt: skip
    found: list[int] = []
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def visit(window: int, _parameter: int) -> bool:
        name = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(ctypes.c_void_p(window), name, 64)
        if name.value in ("Edit", "RichEditD2DPT"):
            found.append(window)
        return True

    foreground = ctypes.c_void_p(user32.GetForegroundWindow())
    user32.EnumChildWindows(foreground, callback_type(visit), None)
    if not found:
        return "(no editor window)"
    buffer = ctypes.create_unicode_buffer(8192)
    user32.SendMessageW(found[0], 0x0D, 8192, ctypes.addressof(buffer))
    return buffer.value.replace("\r\n", "\n").replace("\r", "\n")


def wait_for(read, expected: str, seconds: float = 20) -> str:  # type: ignore[no-untyped-def]
    end = time.monotonic() + seconds
    while (text := read()) != expected and time.monotonic() < end:
        time.sleep(0.1)
    time.sleep(0.3)  # Would show anything typed too much.
    return read() if text == expected else text


def main() -> int:
    faulthandler.dump_traceback_later(420, exit=True)
    app = sys.argv[1]
    command = [app] if app != "source" else [sys.executable, str(LAUNCHER)]
    shots = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    RuleStore().save_rules(RULES)
    # A child that keeps our output open would keep a CI step alive.
    log = open("nimbus.log", "w", encoding="utf-8")
    environment = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    nimbus = subprocess.Popen(
        [*command, "--background"], stdout=log, stderr=log, env=environment
    )
    atexit.register(nimbus.kill)
    keys = WindowsKeys()
    server = Server(("127.0.0.1", 0), Page)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    failures = 0

    def screenshot(name: str) -> None:
        if shots is None:
            return
        shots.mkdir(parents=True, exist_ok=True)
        path = shots / f"{name}.png"
        script = (
            "Add-Type -AssemblyName System.Windows.Forms,System.Drawing;"
            "$b=[Windows.Forms.Screen]::PrimaryScreen.Bounds;"
            "$i=New-Object Drawing.Bitmap $b.Width,$b.Height;"
            "[Drawing.Graphics]::FromImage($i).CopyFromScreen(0,0,0,0,$i.Size);"
            f"$i.Save('{path.resolve()}')"
        )
        subprocess.run(["powershell", "-Command", script], check=False)

    def check(name: str, action, expected: str, read) -> None:  # type: ignore[no-untyped-def]
        nonlocal failures
        for _ in range(3):
            keys.front(*keys.target)
            keys.clear()
            wait_for(read, "", 3)
            action()
            text = wait_for(read, expected)
            if text == expected or not keys.covered():
                break
            print("     again: another window took the keys")
        passed = text == expected
        print("ok  " if passed else "FAIL", name, flush=True)
        if not passed:
            failures += 1
            same = len(os.path.commonprefix([text, expected]))
            print(f"     after {same} of {len(expected)} characters")
            print(f"     expected {expected[same:][:80]!r}")
            print(f"     got      {text[same:][:80]!r}")
            if "GITHUB_ACTIONS" in os.environ:  # Readable without the log.
                print(f"::error::{name}: expected {expected!r:.200}, got {text!r:.200}")
            screenshot(f"fail-{failures}")

    def read_page() -> str:
        return Page.text or ""

    profile = tempfile.mkdtemp()
    chrome = subprocess.Popen(
        [
            browser(),
            f"--app=http://127.0.0.1:{server.server_port}",
            f"--user-data-dir={profile}",
            "--no-first-run",
            "--disable-gpu",
            "--no-default-browser-check",
            "--window-position=0,0",
            "--window-size=900,650",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    atexit.register(chrome.kill)
    end = time.monotonic() + 60
    while Page.text is None and time.monotonic() < end:
        time.sleep(0.2)
    print("page loaded" if Page.text is not None else "page did not load")
    time.sleep(5)
    keys.api.user32.SetCursorPos(400, 300)
    keys.click()
    time.sleep(1)
    keys.front("Nimbus test", None)
    screenshot("browser")

    def typing(text: str):  # type: ignore[no-untyped-def]
        return lambda: keys.type(text)

    print("Browser")
    for name, text, expected in CASES:
        check(name, typing(text), expected, read_page)

    def click_between() -> None:
        keys.type("om")
        keys.click()
        time.sleep(0.2)
        keys.type("w ")

    check("click in between", click_between, "omw ", read_page)

    def with_caps_lock() -> None:
        keys.caps_lock()
        keys.type("caps ")
        keys.caps_lock()

    check("caps lock", with_caps_lock, "caps lock works ", read_page)
    for name, action, expected in keys.extra_cases():
        check(name, action, expected, read_page)
    chrome.terminate()
    time.sleep(2)

    print("Notepad")
    subprocess.Popen(["notepad.exe"])
    time.sleep(5)
    keys.front(None, "Notepad")
    keys.layout("00000409")
    for name, text, expected in CASES:
        expected = expected.replace("⏎", "\n").replace("⇥", "\t")
        check(name, typing(text), expected, read_editor)
    screenshot("editor")
    keys.clear()

    # A second start only opens the window of the running app.
    code = subprocess.run(
        command, timeout=30, check=False, env=environment
    ).returncode
    time.sleep(3)
    screenshot("nimbus")
    alive = nimbus.poll() is None
    print("ok  " if alive and code == 0 else "FAIL", "still running, second start")
    failures += not (alive and code == 0)
    nimbus.terminate()
    print(json.dumps({"failures": failures}))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
