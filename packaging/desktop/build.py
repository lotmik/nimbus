"""Builds dist/Nimbus-Setup.exe on Windows and dist/Nimbus.dmg on macOS."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "packaging" / "desktop"
sys.path.insert(0, str(ROOT / "src"))

from nimbus import __version__  # noqa: E402


def run(*command: object) -> None:
    subprocess.run([str(part) for part in command], cwd=ROOT, check=True)


def build_windows() -> None:
    programs = Path(os.environ["ProgramFiles(x86)"])
    compiler = shutil.which("iscc") or programs / "Inno Setup 6" / "ISCC.exe"
    run(compiler, "/Qp", f"/DVersion={__version__}", HERE / "nimbus.iss")


def build_macos() -> None:
    folder = ROOT / "build" / "dmg"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    # ditto keeps the links inside the app, which its signature covers.
    run("ditto", ROOT / "dist" / "Nimbus.app", folder / "Nimbus.app")
    run("codesign", "--verify", "--deep", "--strict", folder / "Nimbus.app")
    (folder / "Applications").symlink_to("/Applications")
    command = [
        "hdiutil", "create", "-volname", "Nimbus", "-srcfolder", folder,
        "-format", "ULMO", "-ov", ROOT / "dist" / "Nimbus.dmg",
    ]  # fmt: skip
    for _ in range(8):
        try:
            return run(*command)
        except subprocess.CalledProcessError:
            time.sleep(5)  # Often "Resource busy" while macOS scans the new app.
    run(*command)


def main() -> None:
    run(sys.executable, HERE / "make_icons.py")
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", HERE / "nimbus.spec")
    build_macos() if sys.platform == "darwin" else build_windows()


if __name__ == "__main__":
    main()
