"""The PCB card: body, silkscreen traces, antenna glyph and the 26 LED pads."""

from __future__ import annotations

from PySide6.QtCore import QLineF, QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView

from . import theme
from .nodes import PadItem
from .tree_data import BOARD_LAYOUT, ROOT_CELL, edges, path_for, shape_for

#: How long a committed letter flashes bright white-green, in ms.
PULSE_MS = 170
#: How long an unknown code flashes red, in ms.
ERROR_MS = 400


def cell_pos(row: int, col: int) -> QPointF:
    """Scene coordinates of the centre of grid cell ``(row, col)``."""
    return QPointF(theme.ORIGIN_X + col * theme.COL_W, theme.ORIGIN_Y + row * theme.ROW_H)


class BoardView(QGraphicsView):
    """Read-only view of the card. Drive it with :meth:`set_active_code`."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setBackgroundBrush(QBrush(theme.APP_BG))
        # The board is decoration; it must never swallow the spacebar.
        self.setFocusPolicy(Qt.NoFocus)

        self._pads: dict[str, PadItem] = {}
        self._lit: list[str] = []
        self._flash_timer = QTimer(self)
        self._flash_timer.setSingleShot(True)
        self._flash_timer.timeout.connect(self._end_flash)

        self._build()
        outer = QRectF(
            -theme.BOARD_MARGIN, -theme.BOARD_MARGIN,
            theme.BOARD_W + 2 * theme.BOARD_MARGIN,
            theme.BOARD_H + 2 * theme.BOARD_MARGIN,
        )
        self._scene.setSceneRect(outer.adjusted(-10, -10, 10, 10))

    # -- construction ------------------------------------------------------
    def _build(self) -> None:
        self._add_traces()
        for letter, (row, col) in BOARD_LAYOUT.items():
            pad = PadItem(letter, shape_for(letter), cell_pos(row, col))
            self._scene.addItem(pad)
            self._pads[letter] = pad

    def _add_traces(self) -> None:
        """Traces are routed vertical-then-horizontal.

        Every parent/child pair on the card is already axis-aligned, so the
        elbow degenerates to a straight line -- except the two edges off the
        antenna root, whose elbows together form the horizontal bus that T and
        E hang from, exactly as on the card.
        """
        pen = QPen(theme.SILK, theme.TRACE_WIDTH, Qt.SolidLine, Qt.RoundCap)
        for (prow, pcol), (crow, ccol) in edges():
            start, end = cell_pos(prow, pcol), cell_pos(crow, ccol)
            elbow = QPointF(start.x(), end.y())
            for seg in (QLineF(start, elbow), QLineF(elbow, end)):
                if seg.length() > 0.5:
                    self._scene.addLine(seg, pen).setZValue(1)

    # -- background: PCB body, rim, title, antenna -------------------------
    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:  # noqa: N802
        painter.fillRect(rect, theme.APP_BG)
        painter.setRenderHint(QPainter.Antialiasing, True)

        body = QRectF(0, 0, theme.BOARD_W, theme.BOARD_H)
        rim = body.adjusted(
            -theme.BOARD_MARGIN, -theme.BOARD_MARGIN, theme.BOARD_MARGIN, theme.BOARD_MARGIN
        )

        # Brushed metal rim.
        painter.setPen(QPen(theme.PCB_EDGE, 3))
        painter.setBrush(QBrush(QColor("#dfe5ea")))
        painter.drawRoundedRect(rim, 34, 34)

        # Solder-mask body with a soft top-down gradient.
        grad = QLinearGradient(body.topLeft(), body.bottomLeft())
        grad.setColorAt(0.0, theme.PCB_FILL_TOP)
        grad.setColorAt(1.0, theme.PCB_FILL)
        painter.setPen(QPen(theme.PCB_EDGE_INNER, 2))
        painter.setBrush(QBrush(grad))
        painter.drawRoundedRect(body, 22, 22)

        # Keychain hole, top right, as on the card.
        hole_c = QPointF(body.right() - 44, body.top() + 44)
        painter.setPen(QPen(theme.PCB_EDGE, 3))
        painter.setBrush(QBrush(theme.APP_BG))
        painter.drawEllipse(hole_c, 17, 17)

        self._draw_title(painter, body)
        self._draw_antenna(painter)

    def _draw_title(self, painter: QPainter, body: QRectF) -> None:
        font = QFont("Segoe UI", theme.TITLE_SIZE)
        font.setLetterSpacing(QFont.PercentageSpacing, 118)
        painter.setFont(font)
        painter.setPen(QPen(theme.TITLE))
        y, h = body.top() + 22, 46.0
        painter.drawText(QRectF(theme.ORIGIN_X - 40, y, 240, h), Qt.AlignLeft | Qt.AlignVCenter, "MORSE")
        painter.drawText(
            QRectF(theme.ORIGIN_X + 3.2 * theme.COL_W, y, 240, h),
            Qt.AlignLeft | Qt.AlignVCenter, "CODE",
        )

    def _draw_antenna(self, painter: QPainter) -> None:
        """The little dipole glyph marking the root of the tree."""
        c = cell_pos(*ROOT_CELL)
        painter.setPen(QPen(theme.SILK, theme.TRACE_WIDTH, Qt.SolidLine, Qt.RoundCap))
        painter.setBrush(Qt.NoBrush)
        path = QPainterPath()
        path.moveTo(c.x() - 15, c.y() - 24)
        path.lineTo(c.x(), c.y() - 2)
        path.lineTo(c.x() + 15, c.y() - 24)
        path.moveTo(c.x() - 15, c.y() - 24)
        path.lineTo(c.x() + 15, c.y() - 24)
        painter.drawPath(path)

    # -- lighting ----------------------------------------------------------
    def set_active_code(self, code: str) -> None:
        """Light every pad from the root down to *code*, dim the rest."""
        self._flash_timer.stop()
        lit = path_for(code)
        for letter, pad in self._pads.items():
            pad.set_level(PadItem.ON if letter in lit else PadItem.OFF)
        self._lit = lit

    def flash_letter(self, letter: str) -> None:
        """Pulse the resolved pad bright, then dim the whole board."""
        pad = self._pads.get(letter)
        if pad is not None:
            pad.set_level(PadItem.PULSE)
        self._flash_timer.start(PULSE_MS)

    def flash_error(self) -> None:
        """Flash the deepest valid pad red -- the keyed code is not on the board."""
        if self._lit:
            self._pads[self._lit[-1]].set_level(PadItem.ERROR)
        self._flash_timer.start(ERROR_MS)

    def clear_all(self) -> None:
        self._flash_timer.stop()
        self._end_flash()

    def _end_flash(self) -> None:
        for pad in self._pads.values():
            pad.set_level(PadItem.OFF)
        self._lit = []

    # -- scaling -----------------------------------------------------------
    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.fitInView(self._scene.sceneRect(), Qt.KeepAspectRatio)
