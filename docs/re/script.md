# Scenario files (`sc.cpk` entries 0-83)

Lister: `python -X utf8 tools/scdump.py N` (needs `tools/cpkx.py recon`). 2,755 messages, about 73,000 characters of
text. All text the font draws is here: a scan of the EBOOT, `pr.bin` and the odd `union.cpk` entries for glyph-number
runs, Shift-JIS and UTF-8 found only the system-dialog strings below. **Verified** by decoding every file.

## Entry layout

| Offset | Contents |
|---|---|
| 0x0000 | u32: global id of the file's first message (running total over the files; also the voice ID in `vo.cpk`) |
| 0x0080 | u32 0x10, u32 message count, u32 end of this table (from 0x80, 0x10-aligned), u32 0 |
| 0x0090 | u32 per message: byte offset of its `FFF0` from 0x2000 |
| 0x2000 | u32 entry-point table, then u16 bytecode. Zero padding after it |
| end-16 | 16-byte trailer (`containers.md`) |

The first words at 0x2000 are the entry-point table: u32 byte offsets from 0x2000 (first value = the table's own size).
Files 0-73 have one entry; 74-83 have 85, one per conversation slot, each pointing at an `FFFC` (unused slots point at an
empty conversation `FFFC FFF7 8 FFFC FFFF`). A build that changes text length must rewrite the
message table **and** this table. Free space inside an entry after the bytecode: 12-4,080 bytes, so longer English
needs bigger entries: `build.py` takes them, whole sectors with the trailer last. 4 KB more per file works; the game's
load buffer size is still to be measured in phase 5.

## Files

| Files | What | Text box |
|---|---|---|
| 0 | prologue (99 messages) | 22 characters x 3 lines |
| 1-8, 9-16, ... 65-72 | nine character routes of 8 files (opening, then before/after each of three matches, ending) - route borders are a guess from the first lines | same |
| 73 | epilogue | same |
| 74-82 | board-game chatter by player character, two speakers per scene | bubble, 10 characters x 2 lines |
| 83 | board-game lines of the principal and the teacher (西村宗一) | same |

Limits are the longest lines found in the data, not yet measured on screen.

## Opcodes

u16 >= 0xF000; everything lower outside an argument is a glyph number (`font.md`). Dispatcher: vaddr 0x0010A0, table of
0xF9 handlers at vaddr 0x12C5A8 indexed by `op - 0xFF07`; script state at vaddr 0x18ABE8 (`+4` = program counter).
Argument counts of the 39 opcodes the files use, in `tools/scdump.py` `ARGS`: **verified** (the walk stays in step
through all 84 files and hits every offset of every message table; `FA`, `F5`-`F9`, `32`-`34`, `30`, `31` also match the
handlers' program-counter steps). Meanings:

| Op | Args | Meaning | State |
|---|---|---|---|
| FFF0 | id | message: speaker name glyphs, `FFFF`, body | verified |
| FFFE | - | line break; also ends the last line before `FFFB`/`FFFD` | verified |
| FFFB | - | end of page, wait for the button | guess |
| FFFD | - | end of conversation (board files, and at some scene ends) | guess |
| FF68 | id, speaker | voice of message id; speaker 0 吉井明久, 1 姫路瑞希, 2 島田美波, 3 坂本雄二, 4 木下秀吉, 5 土屋康太, 6 霧島翔子, 7 木下優子, 8 清水美春, 9 藤堂カヲル, 10 西村宗一, 11 （ト書き） narration | speaker numbers verified (one name per number over 2,755 messages); that it starts the voice is a guess |
| FF33 | layer, value | set a picture layer (0xFFFF = off), shown by FF32 | guess |
| FF32 | mode, time | run the picture change | guess |
| FF67, FF69 | 2 | sound channel off/on | guess |
| FFF5, FFF6, FFF8, FFF9 | frames | fades | guess |
| FFF4 | frames | wait | guess |
| FF0A, FF0B | pose | board scene: left / right speaker bubble | guess |

`FFF0` ids are local to the file. Some speaker names carry a cast note, e.g. みんな（吉井明久＆坂本雄二＆...）: check in the
marker build whether the game draws the part in parentheses.

## EBOOT strings (UTF-8, NUL-terminated)

About 20 strings at file offsets 0x137F68 and 0x13AF50-0x13B7E0 of the decrypted ELF: save-data and install-data titles
and details, and system-dialog messages (no free space, load/save/install failures). ` \n` breaks lines, `%d` stays,
three contain `UMD®` (`C2 AE`: a scanner that stops there cuts the string in half, e.g. 0x13AFE0, 0x13B0B0, 0x13B118).
The rest of the Japanese UI is pictures (`graphics.md`). Speaker names in story boxes come from the script, not from
the EBOOT.

`PARAM.SFO` TITLE is バカとテストと召喚獣 ポータブル (128-byte slot).
