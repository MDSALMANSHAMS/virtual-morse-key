"""Side panel: decoded text, live code readout, key indicator, speed and buttons."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSlider,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from . import theme
from .decoder import (
    DEFAULT_LETTER_GAP_UNITS,
    DEFAULT_WPM,
    MAX_LETTER_GAP_UNITS,
    MAX_WPM,
    MIN_LETTER_GAP_UNITS,
    MIN_WPM,
)

PANEL_QSS = f"""
QFrame#panel {{
    background: {theme.PANEL_BG};
    border: 1px solid {theme.PANEL_EDGE};
    border-radius: 12px;
}}
QLabel#caption {{ color: {theme.TEXT_DIM}; font-size: 11px; letter-spacing: 2px; }}
QLabel#code {{ color: {theme.ACCENT}; font-family: Consolas, monospace; font-size: 26px; }}
QLabel#hint {{ color: {theme.TEXT_DIM}; font-size: 11px; }}
QTextEdit#out {{
    background: #0d1017;
    border: 1px solid {theme.PANEL_EDGE};
    border-radius: 8px;
    color: {theme.TEXT_MAIN};
    font-family: Consolas, monospace;
    font-size: 22px;
    padding: 8px;
}}
QPushButton {{
    background: #1e2531;
    border: 1px solid {theme.PANEL_EDGE};
    border-radius: 8px;
    color: {theme.TEXT_MAIN};
    padding: 9px 4px;
    font-size: 12px;
}}
QPushButton:hover  {{ background: #27303f; border-color: #3d4859; }}
QPushButton:pressed {{ background: #161c26; }}
QSlider::groove:horizontal {{ background: #232b38; height: 5px; border-radius: 2px; }}
QSlider::handle:horizontal {{
    background: {theme.ACCENT}; width: 14px; margin: -6px 0; border-radius: 7px;
}}
"""


class ControlPanel(QFrame):
    """Everything to the right of the board."""

    restart_clicked = Signal()
    clear_clicked = Signal()
    backspace_clicked = Signal()
    space_clicked = Signal()
    wpm_changed = Signal(float)
    gap_changed = Signal(float)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("panel")
        self.setStyleSheet(PANEL_QSS)
        self.setFixedWidth(330)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        root.addWidget(self._caption("DECODED"))
        self.output = QTextEdit()
        self.output.setObjectName("out")
        self.output.setReadOnly(True)
        self.output.setFocusPolicy(Qt.NoFocus)
        root.addWidget(self.output, 1)

        root.addWidget(self._caption("CURRENT CODE"))
        self.code_label = QLabel("–")
        self.code_label.setObjectName("code")
        self.code_label.setMinimumHeight(38)
        root.addWidget(self.code_label)

        self.key_label = QLabel("key up")
        self.key_label.setObjectName("hint")
        root.addWidget(self.key_label)

        root.addSpacing(4)
        root.addWidget(self._caption("SPEED  (dot vs dash)"))
        self.wpm_slider, self.wpm_value = self._slider_row(
            root, int(MIN_WPM), int(MAX_WPM), int(DEFAULT_WPM), self._on_wpm,
            "How long you must hold SPACE for a dash instead of a dot.",
        )

        root.addWidget(self._caption("LETTER PAUSE  (time to react)"))
        self.gap_slider, self.gap_value = self._slider_row(
            root, int(MIN_LETTER_GAP_UNITS), int(MAX_LETTER_GAP_UNITS),
            int(DEFAULT_LETTER_GAP_UNITS), self._on_gap,
            "How long you may pause between symbols before the letter is committed.\n"
            "Raise it if letters finish before you reach the next dot or dash.\n"
            "2–3 is authentic Morse timing; higher is more forgiving.",
        )

        root.addSpacing(6)
        root.addLayout(self._button_grid())

        hint = QLabel("Hold SPACE to key.\nShort = dot, long = dash.\nPause to end a letter.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        root.addWidget(hint)

        self.wpm_value.setText(f"{self.wpm_slider.value()} wpm")
        self._refresh_gap_label()

    # -- construction helpers ---------------------------------------------
    def _caption(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("caption")
        return label

    def _slider_row(self, parent, lo, hi, value, handler, tip) -> tuple[QSlider, QLabel]:
        """A slider plus its right-hand readout, added to *parent*."""
        row = QHBoxLayout()
        slider = QSlider(Qt.Horizontal)
        slider.setRange(lo, hi)
        slider.setValue(value)
        slider.setFocusPolicy(Qt.NoFocus)
        slider.setToolTip(tip)
        readout = QLabel("")
        readout.setObjectName("hint")
        readout.setFixedWidth(66)
        readout.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        readout.setToolTip(tip)
        row.addWidget(slider, 1)
        row.addWidget(readout)
        parent.addLayout(row)
        slider.valueChanged.connect(handler)
        return slider, readout

    def _button_grid(self) -> QVBoxLayout:
        box = QVBoxLayout()
        box.setSpacing(8)
        specs = [
            [("Backspace", self.backspace_clicked, "Delete the last decoded character"),
             ("Space", self.space_clicked,
              "Insert a word space.\nMorse has no space symbol — a 7-unit pause "
              "makes one automatically; this is a manual shortcut.")],
            [("Clear", self.clear_clicked, "Clear the decoded text"),
             ("Restart", self.restart_clicked, "Clear everything and reset the key")],
        ]
        for row in specs:
            line = QHBoxLayout()
            line.setSpacing(8)
            for text, signal, tip in row:
                btn = QPushButton(text)
                btn.setToolTip(tip)
                # Critical: keep keyboard focus on the window so SPACE keeps keying
                # instead of re-triggering the last-clicked button.
                btn.setFocusPolicy(Qt.NoFocus)
                btn.clicked.connect(signal.emit)
                line.addWidget(btn)
            box.addLayout(line)
        return box

    # -- state -------------------------------------------------------------
    def _on_wpm(self, value: int) -> None:
        self.wpm_value.setText(f"{value} wpm")
        # The pause window is measured in units, so its real duration moves with wpm.
        self._refresh_gap_label()
        self.wpm_changed.emit(float(value))

    def _on_gap(self, value: int) -> None:
        self._refresh_gap_label()
        self.gap_changed.emit(float(value))

    def _refresh_gap_label(self) -> None:
        """Show the pause window in ms -- units alone mean nothing to the user."""
        ms = self.gap_slider.value() * (1200.0 / self.wpm_slider.value())
        self.gap_value.setText(f"{ms:.0f} ms")

    def set_code(self, code: str) -> None:
        self.code_label.setText(" ".join(code) if code else "–")

    def set_key_state(self, down: bool) -> None:
        self.key_label.setText("● KEY DOWN" if down else "key up")
        color = theme.ACCENT if down else theme.TEXT_DIM
        self.key_label.setStyleSheet(f"color: {color}; font-size: 11px;")

    def set_text(self, text: str) -> None:
        self.output.setPlainText(text)
        self.output.moveCursor(QTextCursor.End)
