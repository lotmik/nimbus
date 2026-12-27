# PyInstaller recipe for the Windows program folder.
import re
from pathlib import Path

from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo,
    VarStruct, VSVersionInfo,
)  # fmt: skip

ROOT = Path(SPECPATH).parents[1]
VERSION = re.search(
    r'__version__ = "(.*)"', (ROOT / "src/nimbus/__init__.py").read_text()
).group(1)
ICONS = ROOT / "build" / "icons"

analysis = Analysis(
    [str(ROOT / "packaging/desktop/launch.py")],
    pathex=[str(ROOT / "src")],
    datas=[
        (str(ICONS / "nimbus.png"), "icons"),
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
    icon=str(ICONS / "nimbus.ico"),
    version=version_info,
)
COLLECT(exe, analysis.binaries, analysis.datas, name="Nimbus")
