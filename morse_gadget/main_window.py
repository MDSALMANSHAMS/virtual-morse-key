"""Main window: wires the spacebar key -> decoder -> board LEDs + text panel."""

from __future__ import annotations

import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QWidget

from . import theme
from .board_view import BoardView
from .controls import ControlPanel
from .decoder import UNKNOWN, Decoder

#: How often idle gaps are checked, in ms. Comfortably finer than one unit at
#: 30 wpm (40 ms), so letter/word breaks land within a few ms of the real gap.
TICK_MS = 15


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Virtual Morse Code Gadget")
        self.resize(1180, 860)
        self.setStyleSheet(f"QMainWindow {{ background: {theme.APP_BG.name()}; }}")

        self.text = ""

        self.board = BoardView()
        self.panel = ControlPanel()

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)
        layout.addWidget(self.board, 1)
        layout.addWidget(self.panel)
        self.setCentralWidget(central)

        self.decoder = Decoder(
            on_symbol=self._on_symbol,
            on_letter=self._on_letter,
            on_space=self._on_space,
            on_state=self.panel.set_key_state,
        )

        self.panel.restart_clicked.connect(self.restart)
        self.panel.clear_clicked.connect(self.clear_text)
        self.panel.backspace_clicked.connect(self.backspace)
        self.panel.space_clicked.connect(self.insert_space)
        self.panel.wpm_changed.connect(self.decoder.set_wpm)
        self.panel.gap_changed.connect(self.decoder.set_letter_gap)

        self._tick = QTimer(self)
        self._tick.timeout.connect(lambda: self.decoder.tick(time.perf_counter()))
        self._tick.start(TICK_MS)

        # The window itself owns the key; nothing inside it accepts focus.
        self.setFocusPolicy(Qt.StrongFocus)
        self.setFocus()

    # -- keying ------------------------------------------------------------
    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key_Space:
            # Held keys emit a stream of synthetic presses; only the first is real.
            if not event.isAutoRepeat():
                self.decoder.key_down(time.perf_counter())
            event.accept()
            return
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key_Space:
            if not event.isAutoRepeat():
                self.decoder.key_up(time.perf_counter())
            event.accept()
            return
        super().keyReleaseEvent(event)

    # -- decoder callbacks -------------------------------------------------
    def _on_symbol(self, sym: str, code: str) -> None:  # noqa: ARG002
        self.board.set_active_code(code)
        self.panel.set_code(code)

    def _on_letter(self, letter: str, code: str) -> None:  # noqa: ARG002
        if letter == UNKNOWN:
            self.board.flash_error()
        else:
            self.board.flash_letter(letter)
        self._append(letter)
        self.panel.set_code("")

    def _on_space(self) -> None:
        if self.text and not self.text.endswith(" "):
            self._append(" ")

    # -- buttons -----------------------------------------------------------
    def restart(self) -> None:
        self.decoder.reset()
        self.board.clear_all()
        self.panel.set_code("")
        self.text = ""
        self.panel.set_text(self.text)

    def clear_text(self) -> None:
        self.text = ""
        self.panel.set_text(self.text)

    def backspace(self) -> None:
        if self.decoder.code:
            # Mid-letter: drop the last keyed symbol instead of a decoded char.
            code = self.decoder.undo_symbol()
            self.board.set_active_code(code)
            self.panel.set_code(code)
            return
        self.text = self.text[:-1]
        self.panel.set_text(self.text)

    def insert_space(self) -> None:
        self.decoder.force_letter()
        self._append(" ")

    # -- helpers -----------------------------------------------------------
    def _append(self, ch: str) -> None:
        self.text += ch
        self.panel.set_text(self.text)
