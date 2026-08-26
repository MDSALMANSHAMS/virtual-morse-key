"""Morse binary tree + the physical board layout copied from the reference card.

Conventions, matching the physical Morse-tree card this recreates:
  * a **dash** step moves LEFT  and is drawn as a rounded rectangle pad
  * a **dot**  step moves RIGHT and is drawn as a circle pad
  * the root (antenna glyph) sits at the top centre, column 3

``BOARD_LAYOUT`` stores geometry only. Each letter's Morse code is derived from
``CODES`` so the two can never drift apart -- ``validate_layout()`` asserts that
every pad's shape agrees with the last symbol of its code.
"""

from __future__ import annotations

DOT = "."
DASH = "-"

#: Standard 26-letter international Morse.
CODES: dict[str, str] = {
    "A": ".-",    "B": "-...",  "C": "-.-.",  "D": "-..",   "E": ".",
    "F": "..-.",  "G": "--.",   "H": "....",  "I": "..",    "J": ".---",
    "K": "-.-",   "L": ".-..",  "M": "--",    "N": "-.",    "O": "---",
    "P": ".--.",  "Q": "--.-",  "R": ".-.",   "S": "...",   "T": "-",
    "U": "..-",   "V": "...-",  "W": ".--",   "X": "-..-",  "Y": "-.--",
    "Z": "--..",
}

#: Reverse map: morse code -> letter. The empty string is the root.
TREE: dict[str, str] = {code: letter for letter, code in CODES.items()}

#: Longest code on the board; keying past this can never resolve.
MAX_DEPTH = max(len(c) for c in CODES.values())

# ---------------------------------------------------------------------------
# Board layout: letter -> (row, col). Row 0 / col 3 is the antenna root.
# Transcribed cell-by-cell from the reference card.
# ---------------------------------------------------------------------------
BOARD_LAYOUT: dict[str, tuple[int, int]] = {
    # row 1 -- the all-dash spine to the left, the all-dot spine to the right
    "O": (1, 0), "M": (1, 1), "T": (1, 2), "E": (1, 4), "I": (1, 5),
    "S": (1, 6), "H": (1, 7),
    # row 2
    "Q": (2, 0), "G": (2, 1), "U": (2, 5), "V": (2, 6),
    # row 3
    "Z": (3, 1), "F": (3, 5),
    # row 4
    "Y": (4, 0), "K": (4, 1), "N": (4, 2), "A": (4, 4), "R": (4, 5), "L": (4, 6),
    # row 5
    "C": (5, 1),
    # row 6
    "X": (6, 1), "D": (6, 2), "W": (6, 4), "P": (6, 5),
    # row 7
    "B": (7, 2), "J": (7, 4),
}

ROOT_CELL = (0, 3)


def shape_for(letter: str) -> str:
    """``"dash"`` (rectangle pad) or ``"dot"`` (circle pad) for *letter*."""
    return "dash" if CODES[letter].endswith(DASH) else "dot"


def parent_code(code: str) -> str:
    """The code one step closer to the root."""
    return code[:-1]


def parent_letter(letter: str) -> str | None:
    """The letter whose pad *letter* hangs off, or ``None`` if it hangs off the root."""
    return TREE.get(parent_code(CODES[letter]))


def path_for(code: str) -> list[str]:
    """Letters lit from the root down to *code*.

    ``path_for("....") -> ["E", "I", "S", "H"]`` -- exactly the four green LEDs
    on the reference card. Returns the letters resolved so far; a prefix that
    is not a real letter is impossible in the 26-letter tree (every prefix of a
    valid code is itself valid), but unknown codes yield a short path.
    """
    out: list[str] = []
    for i in range(1, len(code) + 1):
        letter = TREE.get(code[:i])
        if letter is None:
            break
        out.append(letter)
    return out


def cell_of(letter: str) -> tuple[int, int]:
    return BOARD_LAYOUT[letter]


def edges() -> list[tuple[tuple[int, int], tuple[int, int]]]:
    """Every trace on the board as ``(parent_cell, child_cell)`` grid pairs."""
    out = []
    for letter in BOARD_LAYOUT:
        par = parent_letter(letter)
        out.append((ROOT_CELL if par is None else BOARD_LAYOUT[par], BOARD_LAYOUT[letter]))
    return out


def validate_layout() -> None:
    """Sanity-check the transcription. Raises ``AssertionError`` on a mismatch."""
    assert len(BOARD_LAYOUT) == 26, f"expected 26 pads, got {len(BOARD_LAYOUT)}"
    assert len(set(BOARD_LAYOUT.values())) == 26, "two letters share a cell"
    assert ROOT_CELL not in BOARD_LAYOUT.values(), "a letter sits on the root cell"
    for letter, (row, col) in BOARD_LAYOUT.items():
        code = CODES[letter]
        par = parent_letter(letter)
        prow, pcol = ROOT_CELL if par is None else BOARD_LAYOUT[par]
        # A dash child must sit left of (or level with) its parent, a dot child right.
        if code.endswith(DASH):
            assert col <= pcol, f"dash pad {letter} is not left of its parent {par}"
        else:
            assert col >= pcol, f"dot pad {letter} is not right of its parent {par}"
        assert row >= prow, f"{letter} is not below its parent {par}"
        # Every trace except the two off the antenna root is a straight line;
        # the root pair forms the horizontal bus under the antenna, so it is
        # routed vertical-then-horizontal (see board_view._add_traces).
        if par is not None:
            assert row == prow or col == pcol, f"trace {par}->{letter} is not axis-aligned"


validate_layout()
