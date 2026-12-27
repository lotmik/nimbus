"""Builds dist/Nimbus-Setup.exe on Windows."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / "packaging" / "desktop"
sys.path.insert(0, str(ROOT / "src"))

from nimbus import __version__  # noqa: E402


def run(*command: object) -> None:
    subprocess.run([str(part) for part in command], cwd=ROOT, check=True)


def main() -> None:
    run(sys.executable, HERE / "make_icons.py")
    run(sys.executable, "-m", "PyInstaller", "--noconfirm", HERE / "nimbus.spec")
    programs = Path(os.environ["ProgramFiles(x86)"])
    compiler = shutil.which("iscc") or programs / "Inno Setup 6" / "ISCC.exe"
    run(compiler, "/Qp", f"/DVersion={__version__}", HERE / "nimbus.iss")


if __name__ == "__main__":
    main()
