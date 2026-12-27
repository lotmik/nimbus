"""Cards, pills and the switch, in the colors of the system's light or dark theme."""
from __future__ import annotations

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFontDatabase, QPainter, QPaintEvent, QPalette
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QWidget

SHEET = """
#page {{ background: {page}; }}
#card, #toast {{ background: {card}; border: 1px solid {line}; border-radius: 10px; }}
#row {{ background: transparent; border: none; border-top: 1px solid {line}; }}
#row[first="true"] {{ border-top: none; }}
#row:hover {{ background: {hover}; }}
#row[first="true"] {{ border-top-left-radius: 9px; border-top-right-radius: 9px; }}
#row[last="true"] {{
    border-bottom-left-radius: 9px; border-bottom-right-radius: 9px;
}}
#banner {{ background: {accent}; border-radius: 10px; }}
#banner QLabel {{ color: {on_accent}; }}
#banner QPushButton {{
    background: {on_accent}; color: {accent};
    border: none; border-radius: 6px; padding: 6px 14px; font-weight: 600;
}}
#pill {{
    background: {pill}; border-radius: 6px; padding: 4px 9px;
    font-family: "{mono}";
}}
#heading {{ font-weight: 600; }}
#title {{ font-size: 20px; font-weight: 600; }}
#dim {{ color: {dim}; }}
#problem {{ color: {problem}; }}
#delete {{
    background: transparent; border: none; border-radius: 6px; color: {dim};
    padding: 5px 9px;
}}
#delete:hover, #delete:focus {{ background: {pill}; color: {text}; }}
QScrollArea, #list {{ background: transparent; border: none; }}
"""


def _css(color: QColor) -> str:
    return f"rgba({color.red()}, {color.green()}, {color.blue()}, {color.alpha()})"


def is_dark(palette: QPalette) -> bool:
    return palette.color(QPalette.ColorRole.Window).lightness() < 128


def sheet(palette: QPalette) -> str:
    dark = is_dark(palette)
    accent = palette.color(QPalette.ColorRole.Accent)
    light_accent = accent.lightness() > 150
    ink = "255, 255, 255" if dark else "0, 0, 0"
    return SHEET.format(
        mono=QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family(),
        page="#202022" if dark else "#f6f6f7",
        card="#2d2d30" if dark else "#ffffff",
        line=f"rgba({ink}, 28)",
        hover=f"rgba({ink}, 10)",
        pill=f"rgba({ink}, 22)",
        dim=f"rgba({ink}, 165)",
        text=_css(palette.color(QPalette.ColorRole.WindowText)),
        problem="#ff9d94" if dark else "#b3261e",
        accent=_css(accent),
        on_accent="#1c1c1e" if light_accent else "#ffffff",
    )


class Switch(QAbstractButton):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def sizeHint(self) -> QSize:
        return QSize(46, 28)

    def paintEvent(self, _event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        accent = self.palette().color(QPalette.ColorRole.Accent)
        off = QColor("#6b6b70" if is_dark(self.palette()) else "#b9b9be")
        if self.hasFocus():
            painter.setPen(accent)
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), 14, 14)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(accent if self.isChecked() else off)
        painter.drawRoundedRect(track, track.height() / 2, track.height() / 2)
        size = track.height() - 4
        x = track.right() - size - 2 if self.isChecked() else track.left() + 2
        painter.setBrush(QColor("#ffffff"))
        painter.drawEllipse(QRectF(x, track.top() + 2, size, size))
