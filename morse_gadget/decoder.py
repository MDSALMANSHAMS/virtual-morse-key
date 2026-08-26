"""Straight-key timing decoder. Pure Python -- no Qt, so it can be unit-tested.

Standard international Morse timing, all derived from one *unit*::

    unit_ms = 1200 / wpm        # 15 wpm -> 80 ms

    dot          1 unit ON        dash         3 units ON
    symbol gap   1 unit OFF       letter gap   3 units OFF      word gap  7 units OFF

Real fists are sloppy, so the classifier splits at the geometric-ish midpoints:
a press shorter than 2 units is a dot, and gaps break at 2 and 5 units.

Usage::

    d = Decoder(on_symbol=..., on_letter=..., on_space=...)
    d.key_down(t)      # t = time.perf_counter() seconds
    d.key_up(t)
    d.tick(t)          # call periodically while idle so gaps can time out
"""

from __future__ import annotations

from collections.abc import Callable

from .tree_data import DASH, DOT, MAX_DEPTH, TREE

#: Press longer than this many units is a dash.
DASH_THRESHOLD_UNITS = 2.0

DEFAULT_WPM = 15.0
MIN_WPM = 5.0
MAX_WPM = 30.0

#: Silence (in units) that ends the current letter -- tunable at runtime.
#: Textbook Morse says 3, which is a punishing window to hit: at 15 wpm it
#: leaves 240 ms to reach for the next symbol before the letter commits itself.
#: Default is deliberately looser so keying is relaxed; drop it toward 2-3 for
#: authentic timing.
DEFAULT_LETTER_GAP_UNITS = 6.0
MIN_LETTER_GAP_UNITS = 2.0
MAX_LETTER_GAP_UNITS = 20.0
#: Word gap as a multiple of the letter gap, so the two stay proportional
#: however the slider is set (textbook ratio is 7/3 ~= 2.3).
WORD_GAP_RATIO = 2.3

#: Emitted in place of a letter when the keyed code is not on the board.
UNKNOWN = "?"


def unit_ms(wpm: float) -> float:
    """Length of one Morse unit in milliseconds at *wpm* words per minute."""
    return 1200.0 / wpm


class Decoder:
    """Turns key-down/key-up timestamps into Morse symbols and letters.

    Callbacks (all optional):
        on_symbol(sym, code)  -- a dot or dash was recognised; *code* is the
                                 running code including it
        on_letter(letter, code) -- the letter finished; *letter* may be ``"?"``
        on_space()            -- a word gap elapsed
        on_state(down)        -- the key went down / up (for the sidetone LED)
    """

    def __init__(
        self,
        wpm: float = DEFAULT_WPM,
        letter_gap_units: float = DEFAULT_LETTER_GAP_UNITS,
        on_symbol: Callable[[str, str], None] | None = None,
        on_letter: Callable[[str, str], None] | None = None,
        on_space: Callable[[], None] | None = None,
        on_state: Callable[[bool], None] | None = None,
    ) -> None:
        self.wpm = wpm
        self.letter_gap_units = letter_gap_units
        self.on_symbol = on_symbol
        self.on_letter = on_letter
        self.on_space = on_space
        self.on_state = on_state

        self.code = ""              # symbols keyed since the last letter break
        self._down_at: float | None = None
        self._last_up_at: float | None = None
        self._word_pending = False  # a letter is committed, a word gap may still follow

    # -- tuning ------------------------------------------------------------
    def set_wpm(self, wpm: float) -> None:
        self.wpm = max(MIN_WPM, min(MAX_WPM, float(wpm)))

    def set_letter_gap(self, units: float) -> None:
        """How long a pause ends a letter, in units. Independent of :attr:`wpm`."""
        self.letter_gap_units = max(
            MIN_LETTER_GAP_UNITS, min(MAX_LETTER_GAP_UNITS, float(units))
        )

    @property
    def unit(self) -> float:
        """One Morse unit in *seconds*."""
        return unit_ms(self.wpm) / 1000.0

    @property
    def word_gap_units(self) -> float:
        return self.letter_gap_units * WORD_GAP_RATIO

    @property
    def letter_gap_ms(self) -> float:
        """The letter-break window in milliseconds -- what the UI shows."""
        return self.letter_gap_units * self.unit * 1000.0

    @property
    def word_gap_ms(self) -> float:
        return self.word_gap_units * self.unit * 1000.0

    @property
    def is_down(self) -> bool:
        return self._down_at is not None

    # -- keying ------------------------------------------------------------
    def key_down(self, t: float) -> None:
        if self._down_at is not None:
            return  # already held; ignore duplicate press (auto-repeat)
        self._down_at = t
        self._last_up_at = None
        if self.on_state:
            self.on_state(True)

    def key_up(self, t: float) -> None:
        if self._down_at is None:
            return  # release without a matching press
        held = t - self._down_at
        self._down_at = None
        self._last_up_at = t
        if self.on_state:
            self.on_state(False)

        sym = DOT if held < DASH_THRESHOLD_UNITS * self.unit else DASH
        self._word_pending = False
        # Symbols past MAX_DEPTH are still collected so the code resolves to
        # UNKNOWN rather than silently truncating to a wrong letter.
        self.code += sym
        if self.on_symbol:
            self.on_symbol(sym, self.code)

    def tick(self, t: float) -> None:
        """Advance idle timers. Safe to call at any rate; a no-op while keyed."""
        if self._down_at is not None or self._last_up_at is None:
            return
        gap = t - self._last_up_at
        if self.code and gap >= self.letter_gap_units * self.unit:
            self._commit_letter()
        elif not self.code and self._word_pending and gap >= self.word_gap_units * self.unit:
            self._word_pending = False
            self._last_up_at = None
            if self.on_space:
                self.on_space()

    # -- explicit control --------------------------------------------------
    def force_letter(self) -> None:
        """Commit whatever is keyed right now (used by the Restart/Clear buttons)."""
        if self.code:
            self._commit_letter()

    def reset(self) -> None:
        """Drop the in-progress code and all timers."""
        self.code = ""
        self._down_at = None
        self._last_up_at = None
        self._word_pending = False
        if self.on_state:
            self.on_state(False)

    def undo_symbol(self) -> str:
        """Remove the last keyed symbol; returns the new running code."""
        self.code = self.code[:-1]
        return self.code

    # -- internals ---------------------------------------------------------
    def _commit_letter(self) -> None:
        code, self.code = self.code, ""
        letter = TREE.get(code, UNKNOWN)
        # A word gap is measured from the end of the letter, so keep the clock.
        self._word_pending = True
        if self.on_letter:
            self.on_letter(letter, code)
