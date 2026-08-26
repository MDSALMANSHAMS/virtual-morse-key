"""The LED pads: a rounded rectangle (dash) or circle (dot) with a silkscreen label."""

from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QGraphicsItem

from . import theme

# Label placement per letter, copied from the card. Most labels sit below the
# pad; a handful are pushed aside where the traces would collide.
LABEL_SIDE: dict[str, str] = {
    "G": "right", "Z": "right", "F": "right", "N": "right", "L": "right",
    "C": "right", "D": "right", "P": "right", "V": "right", "J": "right",
    "U": "left", "A": "left", "W": "left", "R": "below", "B": "left",
    "O": "above", "M": "above", "T": "above", "E": "above", "I": "above",
    "S": "above", "H": "above", "Q": "below", "Y": "left", "K": "above",
    "X": "left",
}


class PadItem(QGraphicsItem):
    """One letter pad. ``level`` drives the look: 0 = off, 1 = lit, 2 = flash."""

    OFF, ON, PULSE, ERROR = 0, 1, 2, 3

    def __init__(self, letter: str, shape: str, center: QPointF) -> None:
        super().__init__()
        self.letter = letter
        self.shape = shape                      # "dot" | "dash"
        self.level = self.OFF
        self.setPos(center)
        self.setZValue(10)

        if shape == "dot":
            r = theme.DOT_R
            self._body = QRectF(-r, -r, 2 * r, 2 * r)
        else:
            w, h = theme.DASH_W, theme.DASH_H
            self._body = QRectF(-w / 2, -h / 2, w, h)

        self._font = QFont("Segoe UI", theme.LABEL_SIZE)
        self._font.setLetterSpacing(QFont.PercentageSpacing, 105)

    # -- geometry ----------------------------------------------------------
    def boundingRect(self) -> QRectF:
        # Generous margin so the glow and the label are never clipped.
        return self._body.adjusted(-46, -40, 46, 40)

    def label_rect(self) -> QRectF:
        """Where the letter is drawn, relative to the pad centre."""
        side = LABEL_SIDE.get(self.letter, "below")
        b, pad = self._body, 8.0
        size = 30.0
        if side == "above":
            return QRectF(-size / 2, b.top() - pad - size, size, size)
        if side == "below":
            return QRectF(-size / 2, b.bottom() + pad, size, size)
        if side == "left":
            return QRectF(b.left() - pad - size, -size / 2, size, size)
        return QRectF(b.right() + pad, -size / 2, size, size)

    # -- state -------------------------------------------------------------
    def set_level(self, level: int) -> None:
        if level != self.level:
            self.level = level
            self.update()

    # -- painting ----------------------------------------------------------
    def paint(self, painter: QPainter, option, widget=None) -> None:  # noqa: ARG002
        painter.setRenderHint(QPainter.Antialiasing, True)

        if self.level == self.OFF:
            fill, edge = theme.PAD_OFF, theme.PAD_OFF_EDGE
        elif self.level == self.ERROR:
            fill, edge = theme.ERROR, QColor("#ffd5d0")
        elif self.level == self.PULSE:
            fill, edge = theme.LED_PULSE, QColor("#ffffff")
        else:
            fill, edge = theme.LED_ON, theme.LED_ON_EDGE

        if self.level != self.OFF:
            self._paint_glow(painter, fill)

        painter.setPen(QPen(edge, theme.PAD_EDGE_WIDTH))
        painter.setBrush(QBrush(fill))
        if self.shape == "dot":
            painter.drawEllipse(self._body)
        else:
            painter.drawRoundedRect(self._body, theme.DASH_RADIUS, theme.DASH_RADIUS)

        painter.setPen(QPen(theme.SILK if self.level == self.OFF else theme.LED_ON_EDGE))
        painter.setFont(self._font)
        painter.drawText(self.label_rect(), Qt.AlignCenter, self.letter)

    def _paint_glow(self, painter: QPainter, color: QColor) -> None:
        """A soft radial halo -- cheaper and crisper than a drop-shadow effect."""
        radius = max(self._body.width(), self._body.height()) * 1.9
        grad = QRadialGradient(QPointF(0, 0), radius)
        c0 = QColor(color)
        c0.setAlpha(150)
        c1 = QColor(color)
        c1.setAlpha(0)
        grad.setColorAt(0.0, c0)
        grad.setColorAt(0.45, QColor(color.red(), color.green(), color.blue(), 60))
        grad.setColorAt(1.0, c1)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(grad))
        painter.drawEllipse(QPointF(0, 0), radius, radius)
