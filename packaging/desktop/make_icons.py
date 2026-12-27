"""Renders the app icon for Windows into build/icons."""
from __future__ import annotations

import re
import struct
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QRectF
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "data" / "io.github.lotmik.Nimbus.svg"
TARGET = ROOT / "build" / "icons"


def render(svg: bytes, size: int) -> QImage:
    image = QImage(size, size, QImage.Format.Format_ARGB32)
    image.fill(0)
    painter = QPainter(image)
    QSvgRenderer(QByteArray(svg)).render(painter, QRectF(0, 0, size, size))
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
    write_ico(tight, TARGET / "nimbus.ico")


if __name__ == "__main__":
    main()
