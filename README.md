# Virtual Morse Code Gadget

A PySide6 desktop recreation of a Morse-tree decoder card. Hold the **spacebar**
as a straight key; the LEDs light down the tree as you key, and letters land in
the decoded-text panel.

![the app](docs/screenshot.png)

The layout copies a physical PCB keychain: a dark board with the Morse binary
tree in white silkscreen, an antenna glyph at the root, rectangular pads for
dashes and round pads for dots, and green LEDs that light along the path of
whatever you key. Credit for the original object design goes to the makers of
that keychain (nuxgadgets / nuxmodellbau); this is an independent software
reimplementation, not a copy of their artwork.

## Run

```bash
pip install -r requirements.txt
python run.py
```

## How to key

| Action | How |
|---|---|
| dot | tap SPACE (shorter than 2 units) |
| dash | hold SPACE (2 units or longer) |
| next symbol, same letter | keep pauses under the letter-pause window |
| end a letter | pause past that window — the letter appears automatically |
| word space | keep pausing (2.3× the letter window) |

Two independent sliders, because they fix different problems:

- **Speed (dot vs dash)** — 5–30 wpm, default 15. Sets one *unit* = `1200 / wpm` ms,
  i.e. how long you must hold SPACE for a dash instead of a dot.
- **Letter pause (time to react)** — default **480 ms**, range 160–1600 ms at 15 wpm.
  How long you may hesitate between symbols before the letter commits itself.
  Textbook Morse ties this to 3 units, which leaves only ~240 ms to reach the
  next key — far too tight to learn on, so it is decoupled here. Raise it if
  letters finish before you get to the next dot or dash; drop it to 2–3 units
  for authentic timing. The readout shows the real window in milliseconds, and
  the word-space threshold follows it automatically.

**Buttons** — `Backspace` removes the last keyed symbol if you're mid-letter,
otherwise the last decoded character · `Space` inserts a word space (Morse has no
space *symbol* — a 7-unit pause makes one; the button is a manual shortcut) ·
`Clear` empties the text · `Restart` clears everything and resets the key.

A code that isn't on the board (e.g. more than four symbols) decodes to `?` and
flashes the last valid pad red.

## Board layout

Dash = rounded rectangle, going **left**. Dot = circle, going **right**. Root is
the antenna glyph at top centre. Keying `....` lights E → I → S → H across the
top row — the four LEDs lit in the screenshot above.

`morse_gadget/tree_data.py` is the single source of truth: `BOARD_LAYOUT` holds
grid cells only, every code is derived from `CODES`, and `validate_layout()` runs
at import to catch a bad transcription.

## Layout of the code

| File | Role |
|---|---|
| `run.py` | entry point |
| `morse_gadget/tree_data.py` | Morse tree, board grid, `path_for()` |
| `morse_gadget/decoder.py` | timing state machine — **pure Python, no Qt** |
| `morse_gadget/nodes.py` | `PadItem` — one LED pad + label |
| `morse_gadget/board_view.py` | the PCB scene: body, traces, antenna, lighting |
| `morse_gadget/controls.py` | side panel: text, code readout, speed, buttons |
| `morse_gadget/main_window.py` | key handling and wiring |
| `morse_gadget/theme.py` | colors and geometry constants |

## Tests

```bash
pip install pytest
python -m pytest tests -q
```

Covers all 26 letters round-tripping through the decoder, gap thresholds, wpm
scaling, letter-pause independence from wpm, the auto-repeat guard, and the
board transcription.

## Packaging (not built yet)

All assets are code-generated — no image or font files to bundle:

```bash
pip install pyinstaller
pyinstaller --onefile --windowed --name MorseGadget run.py
```

## Planned next

Audio sidetone on key-down · text → Morse playback · microphone decoding ·
practice/quiz mode with WPM + accuracy · numbers and punctuation (the card only
carries the 26 letters).
