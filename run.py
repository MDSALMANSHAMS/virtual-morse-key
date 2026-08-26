"""Entry point: python run.py"""

from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from morse_gadget.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Virtual Morse Code Gadget")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
