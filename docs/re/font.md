# Fonts

Text is stored as u16 glyph numbers, not Shift-JIS. Both fonts share one glyph order (`tools/jpfont.py`):

- 0-3455: JIS X 0208 rows 1-7 and 16-47 in order, without undefined cells and without ◯ (row 2, cell 94); the
  box-drawing row 8 is missing too. So 0 = full-width space, 146 = ０, 156 = Ａ, 182 = ａ, 208 = ぁ, 211 = い, 3455 = 腕.
- 3456-3479: 吼喩囁囮奢屓恫愕拇檻鬱殲璧絆翔舐贄贅贔邉餞騙傲驕 (read by eye, zoomed; 邉 may be 邊).
- 3480-3493: blank cells.

**Verified**: rendered both ends of the table, and all 84 scripts decode to clean Japanese with no code out of range.

| Font | Where | Cell | Glyphs |
|---|---|---|---|
| large | `lt.bin`, offset 0 | 92 bytes: 18 rows of 5 bytes (20 px, 2bpp, low bits left) + 2 bytes | 3,494 |
| small, bold | `pr.bin` 0x32000 | 56 bytes: 14 rows of 4 bytes (16 px, 2bpp) | 3,494 |

## Drawing code (read from the disassembly, not traced live unless noted)

- vaddr 0x29EE4, called only from 0x29D98: picks the glyph address from the glyph number and the size argument (14-24,
  jump table at vaddr 0x137A50): size 18 -> `base + n * 92`, size 16 -> `base + n * 64`, size 14 -> `base + n * 56`;
  a flag selects 4bpp variants (`n * 194 + 2` at size 18) that this disc doesn't ship. It skips n >= 0xD98 (3480).
- Before that, with one flag set, it swaps punctuation and small kana (n = 1, 2, 0x1B, 0x23 ...) for n = 0xD80-0xD9D:
  the vertical-writing forms of another build of this engine; here those cells are the 24 extra kanji. Guess: unused.
- Blitters: 0x29580 (18 px), 0x29784 (16 px), 0x29B84 (14 px).
- The advance per glyph is decided by the callers of 0x29D98: find it in phase 5. Phase-5 entry point for the VWF.

There are no half-width glyphs and no width table was found in either font. English therefore needs new narrow glyphs
plus an advance-width patch in the text drawing code (phase 5), or a VWF. Glyph space for them: the 24 + 14 cells above,
and every kanji cell once the script is English.
