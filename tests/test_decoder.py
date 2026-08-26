"""Timing-decoder and board-layout tests. Qt-free -- run with plain ``pytest``."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from morse_gadget.decoder import (  # noqa: E402
    DEFAULT_LETTER_GAP_UNITS,
    UNKNOWN,
    WORD_GAP_RATIO,
    Decoder,
)
from morse_gadget.tree_data import BOARD_LAYOUT, CODES, edges, path_for  # noqa: E402


class Fist:
    """Simulated straight key driving a Decoder on a virtual clock."""

    def __init__(self, wpm: float = 15.0, letter_gap: float = DEFAULT_LETTER_GAP_UNITS) -> None:
        self.letters: list[str] = []
        self.spaces = 0
        self.symbols: list[str] = []
        self.d = Decoder(
            wpm=wpm,
            letter_gap_units=letter_gap,
            on_symbol=lambda s, c: self.symbols.append(s),
            on_letter=lambda ch, c: self.letters.append(ch),
            on_space=lambda: setattr(self, "spaces", self.spaces + 1),
        )
        self.t = 0.0

    def send(self, code: str, gap_units: float | None = None) -> None:
        """Key *code* then hold silence for *gap_units*, ticking as the app does.

        *gap_units* defaults to just past the decoder's letter-break threshold.
        """
        if gap_units is None:
            gap_units = self.d.letter_gap_units + 1.0
        for i, sym in enumerate(code):
            self.d.key_down(self.t)
            self.t += (1.0 if sym == "." else 3.0) * self.d.unit
            self.d.key_up(self.t)
            self._idle(gap_units if i == len(code) - 1 else 1.0)

    def _idle(self, units: float) -> None:
        steps = 40
        for _ in range(steps):
            self.t += units * self.d.unit / steps
            self.d.tick(self.t)


def test_dot_and_dash_classification():
    f = Fist()
    f.send("..--")
    assert f.symbols == [".", ".", "-", "-"]


def test_every_letter_round_trips():
    for letter, code in CODES.items():
        f = Fist()
        f.send(code)
        assert f.letters == [letter], f"{letter} ({code}) decoded as {f.letters}"


def test_letter_gap_commits_without_further_keying():
    f = Fist()
    f.send("....")
    assert f.letters == ["H"]
    assert f.d.code == ""


def test_word_gap_emits_one_space():
    f = Fist()
    f.send("...", gap_units=f.d.word_gap_units + 1.0)
    assert f.letters == ["S"]
    assert f.spaces == 1


def test_short_gap_does_not_break_the_letter():
    f = Fist()
    f.send("....", gap_units=1.0)
    assert f.letters == []          # still mid-letter
    assert f.d.code == "...."


# -- the letter-pause slider ----------------------------------------------
def test_letter_pause_is_independent_of_wpm():
    """The whole point of the second slider: react time does not track dot length."""
    tight, loose = Fist(letter_gap=2.0), Fist(letter_gap=12.0)
    # A 5-unit pause mid-letter: breaks the tight fist, survives the loose one.
    for f in (tight, loose):
        f.send(".", gap_units=5.0)
    assert tight.letters == ["E"]
    assert loose.letters == [] and loose.d.code == "."


def test_raising_the_pause_lets_a_slow_hand_finish_a_letter():
    """Dawdling 8 units between every symbol still yields one letter, not four."""
    f = Fist(letter_gap=12.0)
    for _ in range(4):
        f.d.key_down(f.t)
        f.t += f.d.unit
        f.d.key_up(f.t)
        f._idle(8.0)
    assert f.letters == [] and f.d.code == "...."
    f._idle(5.0)                      # cumulative pause now passes 12 units
    assert f.letters == ["H"]


def test_word_gap_tracks_the_letter_pause():
    f = Fist(letter_gap=8.0)
    assert f.d.word_gap_units == 8.0 * WORD_GAP_RATIO
    f.send("...", gap_units=f.d.letter_gap_units + 1.0)
    assert f.letters == ["S"] and f.spaces == 0   # letter only, no space yet
    f._idle(f.d.word_gap_units)
    assert f.spaces == 1


def test_set_letter_gap_clamps():
    d = Decoder()
    d.set_letter_gap(0.1)
    assert d.letter_gap_units == 2.0
    d.set_letter_gap(999.0)
    assert d.letter_gap_units == 20.0


def test_default_pause_is_forgiving():
    """Regression guard: the shipped default must not be textbook-tight."""
    assert DEFAULT_LETTER_GAP_UNITS >= 5.0
    assert Decoder(wpm=15.0).letter_gap_ms >= 400.0


def test_unknown_code_yields_question_mark():
    f = Fist()
    f.send("........")             # deeper than any pad on the board
    assert f.letters == [UNKNOWN]


def test_duplicate_key_down_is_ignored():
    """Guards the auto-repeat path: a held key must produce one symbol."""
    f = Fist()
    f.d.key_down(0.0)
    f.d.key_down(0.01)
    f.d.key_down(0.02)
    f.d.key_up(0.05)
    assert f.symbols == ["."]


def test_release_without_press_is_ignored():
    f = Fist()
    f.d.key_up(1.0)
    assert f.symbols == []


def test_wpm_changes_the_dash_threshold():
    slow, fast = Fist(wpm=5), Fist(wpm=30)
    # 150 ms press: a dot at 5 wpm (unit 240 ms), a dash at 30 wpm (unit 40 ms).
    for f in (slow, fast):
        f.d.key_down(0.0)
        f.d.key_up(0.150)
    assert slow.symbols == ["."]
    assert fast.symbols == ["-"]


def test_undo_symbol():
    f = Fist()
    f.d.key_down(0.0); f.d.key_up(0.02)
    f.d.key_down(0.1); f.d.key_up(0.12)
    assert f.d.code == ".."
    assert f.d.undo_symbol() == "."


# -- board layout ----------------------------------------------------------
def test_reference_photo_paths():
    """The four LEDs lit on the reference card are E-I-S-H for code '....'."""
    assert path_for("....") == ["E", "I", "S", "H"]
    assert path_for(".-..") == ["E", "A", "R", "L"]
    assert path_for("---") == ["T", "M", "O"]


def test_layout_covers_every_letter():
    assert set(BOARD_LAYOUT) == set(CODES)
    assert len(edges()) == 26
