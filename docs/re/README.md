# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise. EBOOT: "file offset" is in the decrypted ELF
(`work/eboot.elf`), "vaddr" is the module address; code file offset = vaddr + 0xC0, RAM = vaddr + 0x08804000.
Start with `python -X utf8 tools/cpkx.py recon`, which fills `work/`.

| File | Covers | State |
|---|---|---|
| `containers.md` | disc files, CPK encryption, entry trailer, `pr.bin`, install copy, free space | verified except where marked |
| `script.md` | where all text is, scenario format, opcodes, message and entry tables, EBOOT strings and their pointers | text and pointers verified (`tests/test_text.py`); most opcode meanings guessed |
| `font.md` | glyph order, both fonts, glyph blitter | glyphs verified; code read statically |
| `text-engine.md` | who draws which text, the English build's proportional text code (`tools/vwf.c`, `tools/engine.py`) | verified in the game with the marker build |
| `debug.md` | game state in RAM, main modes, board, the debug tool `tools/debug/warp.py` | verified by its scenes |
| `graphics.md` | picture format, set-offset tables, survey of all Japanese in pictures and movies | verified (static sweep) |

Earlier work: no English patch, tool or format notes for this game turned up (web search 2026-12-23; tcrf.net has a page
but is off limits). Developer: Vridge; engine middleware: CRI ADX and CPK.
