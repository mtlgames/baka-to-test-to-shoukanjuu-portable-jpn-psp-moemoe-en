# Disc and containers

Tools: `tools/cpkx.py recon` rebuilds everything below under `work/` (disc files, CPK entries, plain ELF) in seconds.

## Disc (`/PSP_GAME`)

| File | What | State |
|---|---|---|
| `SYSDIR/EBOOT.BIN` | encrypted `~PSP`; `pyeboot.decrypt` gives a relocatable ELF (3 program headers, `.rel` sections kept) | verified (decrypts, disassembles) |
| `SYSDIR/BOOT.BIN` | all zeros | verified |
| `USRDIR/DATA/sc.cpk` | 84 scenario files + entry 84 (`voice_not_exist`): `script.md` | verified |
| `USRDIR/DATA/union.cpk` | 0-999 audio (ADX, `80 00`), 1000-1189 pictures and models: `graphics.md` | verified |
| `USRDIR/DATA/vo.cpk` | 2,755 ADX voice files, one per message: entry ID = global message id | verified by count (2,755 messages); the pairing itself is a guess from the ids |
| `USRDIR/DATA/lt.bin` | 18-row text font: `font.md` | verified |
| `USRDIR/DATA/pr.bin` | resident data: system-message atlas, quick-save UI, 14-row font, tables: below | verified |
| `USRDIR/DATA/se.acx` | sound effects (ACX) | guess (name, big-endian offset table) |
| `USRDIR/DATA/{op,ed,MOV_PR}.pmf` | movies: `graphics.md` | verified |
| `INSDIR/0000.DNS` | PGD (drm_type 1, block 0x400, data_off 0x90) holding a byte-identical `union.cpk`: the data-install copy | verified (decrypted with `tools/pgd.py`, `cmp` equal; `pgd.build()` gives the disc's file back) |

**Installed copy:** the game reads it only while Options > インストールデータ is オン (default オフ); until then it opens the
disc's `union.cpk`, even with a complete install. **Verified** by the emulator's file log and by breaking the installed
file: option off, no difference; option on, black screen instead of the first scene, and fine again with a good copy. So
the build re-encrypts the new `union.cpk` into `0000.DNS`, and the README must tell players who installed the Japanese
data to install again (or leave the option off), else they see the original pictures.

## CPK

ITOC-only (no names, files are read by ID), Align 2048, nothing compressed (size = csize for every entry). The `@UTF`
tables of the header and the ITOC are XORed with CRI's keystream (`m = 0x655F; b ^= m; m *= 0x4115`), so stock tools
fail on `1F 9E F3 F5`; `cpkx.plain()` clears them, `tools/cpk.py` lists them, `cpkx.rebuild()` packs new entries and encrypts
again. **Verified:** a rebuild with no edits is the original (`tests/test_identity.py`).

**The game ignores the CPK index.** It finds entries by tables in the EBOOT, one per archive: per entry u16 first sector
(from the CPK's ContentOffset) and u16 sector count. The archive list is at file offset 0x154A70: name[16], u32 entry
count, u32 first id (`vo.cpk` 2,755; `sc.cpk` 85; `union.cpk` 1,190, then again in parts: 1,000 from id 0, 105 from 1000,
42 from 1105, 26 from 1147, 6 from 1173, ...).

- `sc.cpk`: table at file offset 0x145000. `eboot.scenarios()` rewrites it, `eboot.sign()` signs the EBOOT again.
  **Verified:** with every scenario file 4 KB longer, each scenario load hung until this table was rewritten.
- `union.cpk`, `vo.cpk`: tables not mapped (a part of the `union.cpk` one is at 0x12D798). `build.py` refuses a picture that changes its
  sector count, so they stay right. To lift that, map them first, and mind `0000.DNS`: moved entries re-encrypt.

## 16-byte trailer

Every `sc.cpk` entry, `union.cpk` entries 1000-1189, `lt.bin` and `pr.bin` end in a checksum (the audio entries don't):
two u64, the wrapping sums of the even and the odd u64 words before the trailer, each starting from
0x1111111111111111 (seed at vaddr 0x137710; check at vaddr 0x271D0). `cpkx.seal(b)` recomputes it.

**The game checks it. Reseal every edited file.** Verified: `seal()` reproduces all 277 trailers of the dump
(`tests/test_script_format.py` covers `sc.cpk`), and flipping one trailer byte of entry 1103 leaves a black screen where
that picture should come up, for good. The sets inside a multi-set picture entry have trailers of their own too
(`graphics.md`). Edited `lt.bin`, `pr.bin` (a bar under every glyph) and longer scenario files with new trailers load and
show on screen.

## In memory

`lt.bin`, `pr.bin` and the current scenario entry each sit whole in RAM: 0x099AA000, 0x09904000, 0x09816000 in the
prologue (verified: RAM dump against the files, savestate `work/states/prologue.ppst`).

## Free space

- **Files:** scenario files can grow by whole sectors (table above). Their load buffer holds
  0x1B000 bytes (the longest file has 0x5000). `lt.bin` grows with its buffer and load size (`tools/engine.py`). Pictures must keep their sector count.
- **EBOOT:** no real free block. Zero runs of 512+ bytes are candidates only, to be trap-tested before use: vaddr
  0x157A18 (2,077 bytes), 0x159B45 (2,075), 0x1339FF (1,977), 0x15392E (1,110), 0x15D2B4 (1,058). All are in data.
- Segment 1 (code + read-only data) is vaddr 0-0x15F2C4 with file size = memory size; segment 2 (data + bss) is
  0x15F2C8-0x323069. Larger hook code would go in as growth of segment 2 past the bss (guess, not tried).

## `pr.bin` (loaded whole)

| Offset | Contents | State |
|---|---|---|
| 0x00000 | 512x240 4bpp swizzled atlas: 15 rows of 16 px holding the system-message fragments (`graphics.md` P1) | verified (rendered) |
| 0x0F000 | same texture sheet, 144 more rows: quick-save/load window, buttons, 1-12 badges | verified (rendered) |
| 0x18000 | strip set, 16,384 bytes: tiny debug-style font, digits and Latin letters first | rendered; use is a guess |
| 0x19000 | strip set, 256x192 8bpp: button prompts, © line, CHARACTER MAP TURN SELECT GAME STAGE RESULT, digits (`graphics.md` P3, P4) | verified (rendered) |
| 0x1C000 | strip set, 512x128 8bpp: message window, LOG / BACK side banners, arrows; no Japanese | verified (rendered) |
| 0x20800-0x30FFF | rain lines and clouds, 4bpp | verified (rendered) |
| 0x31000, 0x31800 | strip sets, 128x64 8bpp: star and circle shapes | verified (rendered) |
| 0x32000-0x61C4F | second text font, 3,494 glyphs of 56 bytes: `font.md` | verified (rendered) |
| 0x66200-0x708FF | table, 256 of every 512 bytes used | unknown, no text runs |
| 0x82000-0x95FFF.. | UCS-2 -> JIS X 0208 code table (u16 per code point) | verified at U+0000-0020, U+3000 |
| 0xA1400-0xA5400 | rest of that table, then `MAS2` and board tables | guess |
