# Text drawing code

Read from the disassembly (`tools/xref.py`, vaddrs of the decrypted ELF; RAM = 0x08804000 + vaddr). bss addresses in code are
relative to segment 1: RAM = 0x08804000 + 0x15F2C8 + value.

## One glyph

Function table at 0x137908: +4 `draw18` (0x29D80), +8 `draw` (0x29EE4): `(glyph, font, dst, colour, stride px, size, 4bpp flag)`.
It ORs 2bpp pixels into a 4bpp texture (`v ? v + 3 * colour : 0`, `+15 * 16` layout: low nibble = left pixel). Pixel 1 is the
brightest. Nothing else reads the fonts. Bytes 90-91 of every `lt.bin` cell and the top 4 bits of every row of `pr.bin`'s
14-row cells are zero in the original: the VWF keeps the advance there.

## Who draws strings (each steps 9 bytes = 18 px, or 7 bytes = 14 px, per character)

| Function | Draws | Shown by |
|---|---|---|
| 0x82BA0 | one typed glyph of a story message (from 0x2BA8), and the whole message for the log (0x82CE8) | 0x4B80: 22 x 3 quads of 18 px, 16 px apart, with a pop-in animation |
| 0x82548 | speaker name of story box and log (copied by 0x82344: at most 6-7 glyphs, stops at `（`) | 0x3710: one quad per character, 16 px apart; offset from 0x82420 |
| 0x58794 | one typed glyph of board chatter (14 px, row N * 14 of a 256x64 texture) | 0x598B4 -> 0x596C0, 10 per row; name 0x5979C, centred by character count |
| 0x8212C | any EBOOT string, `FFFE` = next row; called by 0x82260 with a texture descriptor (stride at +0x1C) | below |
| 0x6E84, 0x82834, 0x8292C | choices and name pop-ups: **dead**, no script uses their opcodes (FF5E, FF5F, FF41, FF42) | |

0x81F54 copies a string for 0x8212C, with a cap in characters (15 album and scene, 20 sound, 100 profile and stage) and notes
the row lengths in characters at the start of its work buffer (+0 longest, +1 rows, +4.. each row).

- Board windows (0x53400-0x54600): a list of strings with x, y (`0x53758(list, table, index, x)`), drawn in one texture. 0x53E44
  shows them: 0x538FC = longest row in characters, quads of `size` px. Centring by character count: list flag +0xC, and the
  callers 0x54B70, 0x57044 (card title), 0x3E2DC (tile name).
- Extras lists: album 0x6CF74, scenes 0x6F910 (12 quads per row), sound 0x71EE4 (scrolls when longer than 13 characters).
- Free play, profiles, stage texts: 0x73F50, quads by the row lengths of 0x81F54, 16 or 12 px apart.
- Quick-save preview: 0x64FE4 draws what 0x64E00 recorded while typing (at most 20 characters x 4 rows).

## English build (`tools/vwf.c`, linked in by `tools/engine.py`)

- The game still shows texture cells of SIZE texels, STEP px apart (18/16; 14/12 in chatter and free play; no overlap in
  board windows, the sound list and the quick-save strip). The new code draws a line pixel by pixel into the cell that
  shows each pixel, so no display code changed and counts are still counts of cells: `ceil(pixels / STEP)`.
- Board windows, card titles and tile names are centred by pixels: `window_longest`, `window_row` and `title_width` give them,
  the patches at 0x53F1C, 0x54C20, 0x570F8 and 0x3E41C use them. The letter j hangs under the one before it (`KERN_J`). Profiles and stages centre their first line by
  counting letters (0x741FC, 0x74248): `first_row` gives the cells instead.
- Prompts and banners stand at a fixed x that suited the Japanese: `CENTRE` in `tools/english.py` sets each from the English width.
- A stage text's second line is never drawn: keep its `[n][n]` after the title. The effect window has room for 4 lines, the stage
  window for 5 below the title.
- Typing draws two letters a tick (0x2BA8), so English lasts about as long as Japanese.
- New code sits over the functions it replaces and over dead ones: the choice menu (0xA218, opcodes FF5E/FF5F) and pop-up
  names (FF8C, FF42), which no script uses. The new relocations go behind the last ones.
- EBOOT strings sit behind the glyphs of `lt.bin` (0x4E7B0: count, then pointer vaddr and offset each); `load_strings` sets
  the game's pointer tables after the fonts load. `tools/engine.py` lists every other patched instruction.
- The chatter bubble is 96 px wider (3-slice sprite 0x15D-0x15F, 0x59AB8): 18 cells a row instead of 10.
- The quick-save list records 31 characters a row instead of 20.

## Boxes

`BOX` in `tools/english.py` has each box's font, width and lines; `docs/boxes.tsv` names a shot of a line that fills each one.
Table `board` lands in some 25 boxes: `BOARD` in `tools/gametext.py` has the box of every number, from the callers of
0x53758/0x536D8. Its `unused` numbers have no caller (those words are drawn as pictures); はい/いいえ of the buy and raise prompts and
the rent menu are pictures too.

## Buffers

0x15C58 allocates them: `lt.bin` 0x4E800 (exact file size), `pr.bin` 0xA5800, scenario entry 0x1B000 (longest file on the disc:
0x5000, so scenario files have 88 KB to grow), work area 0xD8000. Load table at 0x153E90 (16 bytes per file: 0, file number, size, sectors).
Free heap (counter at RAM 0x08ACC8C4), lowest seen: 3.8 MB in a board battle.
