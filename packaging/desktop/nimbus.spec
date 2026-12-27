# PyInstaller recipe for the Windows program folder and the macOS app.
import re
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parents[1]
VERSION = re.search(
    r'__version__ = "(.*)"', (ROOT / "src/nimbus/__init__.py").read_text()
).group(1)
MAC = sys.platform == "darwin"
ICONS = ROOT / "build" / "icons"
APP_ID = "io.github.lotmik.Nimbus"

analysis = Analysis(
    [str(ROOT / "packaging/desktop/launch.py")],
    pathex=[str(ROOT / "src")],
    datas=[
        (str(ICONS / "nimbus.png"), "icons"),
        (str(ICONS / "menubar.png"), "icons"),
        (str(ROOT / "LICENSE"), "."),
    ],
    excludes=["tkinter", "gi", "unittest", "pydoc"],
)
# Parts of Qt that a plain window never loads.
UNUSED = re.compile(
    r"opengl32sw|Qt6?(Qml|Quick|Pdf|VirtualKeyboard|OpenGL|Svg)"
    r"|translations|platforminputcontexts|imageformats|tls|networkinformation"
)
analysis.binaries = [item for item in analysis.binaries if not UNUSED.search(item[0])]
analysis.datas = [item for item in analysis.datas if not UNUSED.search(item[0])]

version_info = None
if not MAC:
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
        VarStruct, VSVersionInfo,
    )  # fmt: skip

    numbers = tuple([*map(int, VERSION.split(".")), 0, 0, 0][:4])
    names = {
        "CompanyName": "lotmik",
        "FileDescription": "Nimbus",
        "FileVersion": VERSION,
        "LegalCopyright": "MIT License",
        "OriginalFilename": "Nimbus.exe",
        "ProductName": "Nimbus",
        "ProductVersion": VERSION,
    }
    version_info = VSVersionInfo(
        ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
        kids=[
            StringFileInfo(
                [StringTable("040904B0", [StringStruct(*i) for i in names.items()])]
            ),
            VarFileInfo([VarStruct("Translation", [1033, 1200])]),
        ],
    )

exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="Nimbus",
    console=False,
    icon=str(ICONS / ("nimbus.icns" if MAC else "nimbus.ico")),
    version=version_info,
    target_arch="universal2" if MAC else None,
)
folder = COLLECT(exe, analysis.binaries, analysis.datas, name="Nimbus")
if MAC:
    app = BUNDLE(
        folder,
        name="Nimbus.app",
        icon=str(ICONS / "nimbus.icns"),
        bundle_identifier=APP_ID,
        version=VERSION,
        info_plist={
            "CFBundleDisplayName": "Nimbus",
            "LSMinimumSystemVersion": "14.0",
            "LSUIElement": True,  # Lives in the menu bar, not in the Dock.
            "NSHighResolutionCapable": True,
        },
    )
