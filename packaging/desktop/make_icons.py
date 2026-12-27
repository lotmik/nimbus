"""Renders the app icon for Windows and macOS into build/icons."""
from __future__ import annotations

import re
import struct
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QRectF
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "io.github.lotmik.Nimbus.svg"
TARGET = ROOT / "build" / "icons"
CLOUD = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="7 -11 132 132">
<path d="M37 98a27 27 0 0 1-2-54 38 38 0 0 1 73-5 29.500 29.500 0 0 1 0 59z"/></svg>"""


def render(svg: bytes, size: int, margin: float = 0) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    inset = size * margin
    area = QRectF(inset, inset, size - 2 * inset, size - 2 * inset)
    QSvgRenderer(QByteArray(svg)).render(painter, area)
    painter.end()
    return image


def png(image: QImage) -> bytes:
    buffer = QBuffer()
    buffer.open(QBuffer.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


def write_ico(svg: bytes, path: Path) -> None:
    sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
    images = [png(render(svg, size)) for size in sizes]
    offset = 6 + 16 * len(sizes)
    header = struct.pack("<HHH", 0, 1, len(sizes))
    for size, data in zip(sizes, images):
        header += struct.pack(
            "<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), offset
        )
        offset += len(data)
    path.write_bytes(header + b"".join(images))


def main() -> None:
    _app = QGuiApplication(["icons", "-platform", "offscreen"])
    TARGET.mkdir(parents=True, exist_ok=True)
    svg = SOURCE.read_bytes()
    # The key fills most of the drawing, so the edges can go on small icons.
    tight = re.sub(rb'viewBox="0 0 128 128"', b'viewBox="8 6 112 118"', svg)
    render(tight, 256).save(str(TARGET / "nimbus.png"))
    render(CLOUD.encode(), 44).save(str(TARGET / "menubar.png"))
    write_ico(tight, TARGET / "nimbus.ico")
    if sys.platform == "darwin":
        iconset = TARGET / "nimbus.iconset"
        iconset.mkdir(exist_ok=True)
        for size in (16, 32, 128, 256, 512):
            render(svg, size).save(str(iconset / f"icon_{size}x{size}.png"))
            render(svg, size * 2).save(str(iconset / f"icon_{size}x{size}@2x.png"))
        subprocess.run(["iconutil", "-c", "icns", str(iconset)], check=True)


if __name__ == "__main__":
    main()
