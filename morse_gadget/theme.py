"""Colors, sizes and fonts for the PCB-style board.

Everything is code-generated (no image/font assets) so the app freezes cleanly
into a one-file PyInstaller exe.
"""

from PySide6.QtGui import QColor

# --- PCB body -------------------------------------------------------------
PCB_FILL = QColor("#12161f")          # dark navy solder mask
PCB_FILL_TOP = QColor("#1c2230")      # subtle vertical gradient
PCB_EDGE = QColor("#c9d1d9")          # brushed metal rim
PCB_EDGE_INNER = QColor("#5b6470")

# --- Silkscreen -----------------------------------------------------------
SILK = QColor("#b9c2cc")              # trace / outline white
SILK_DIM = QColor("#7f8894")          # label grey
TITLE = QColor("#9aa4b0")

# --- LED pads -------------------------------------------------------------
PAD_OFF = QColor("#2b3444")           # unlit pad fill
PAD_OFF_EDGE = QColor("#8f98a4")
LED_ON = QColor("#3dff5e")            # bright green LED
LED_ON_EDGE = QColor("#c9ffd4")
LED_GLOW = QColor(61, 255, 94, 200)
LED_PULSE = QColor("#ccffd6")         # commit flash
ERROR = QColor("#ff5a4d")             # unknown-code flash

# --- App chrome -----------------------------------------------------------
APP_BG = QColor("#0b0e14")
PANEL_BG = "#151a24"
PANEL_EDGE = "#2a3240"
TEXT_MAIN = "#e6edf3"
TEXT_DIM = "#8b95a3"
ACCENT = "#3dff5e"

# --- Board geometry (scene units) ----------------------------------------
COL_W = 78.0          # horizontal spacing between grid columns
ROW_H = 74.0          # vertical spacing between grid rows
ORIGIN_X = 70.0       # scene x of grid column 0
ORIGIN_Y = 118.0      # scene y of grid row 0 (the antenna row)

DOT_R = 17.0          # circle pad radius
DASH_W = 44.0         # rectangle pad width
DASH_H = 26.0         # rectangle pad height
DASH_RADIUS = 5.0     # rect corner rounding

TRACE_WIDTH = 2.6
PAD_EDGE_WIDTH = 2.2
LABEL_SIZE = 17
TITLE_SIZE = 30

BOARD_W = ORIGIN_X * 2 + COL_W * 7
BOARD_H = ORIGIN_Y + ROW_H * 7 + 70.0
BOARD_MARGIN = 26.0   # metal rim thickness around the PCB
