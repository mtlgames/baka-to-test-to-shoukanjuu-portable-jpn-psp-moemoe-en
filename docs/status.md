# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build (not started). Last build: no edits yet, so byte-identical to the dump (2026-12-23).
- **Done:**
  - Phase 0, setup. Cold boot -> title is `tools/routes/boot.txt`.
  - Phase 1, recon: `docs/re/` covers containers, script, font, graphics survey and free space. Start with
    `python -X utf8 tools/cpkx.py recon`, which fills `work/`. Read the script with `tools/scdump.py N`, render pictures
    with `tools/unpics.py`.
  - Phase 2, debug tool: `tools/debug/warp.py` reaches the scenes of `tools/debug/scenes.tsv` from a cold boot (every
    scenario file, match, menu, prompt, card, tile event, battle, credits), proves each by RAM flags, shoots it and saves a
    state. `view` shows story messages, board chatter and EBOOT strings in the game's own box. `docs/re/debug.md`.
  - Phase 3, identity build: `tools/build.py` unpacks and repacks `sc.cpk`, `union.cpk`, `lt.bin`, `pr.bin` and `0000.DNS`;
    with no edits the ISO is the dump (`tests/test_identity.py`). `build.pack(edits)` takes `{(file, id): bytes}`, redoes
    checksums, CPK index and `0000.DNS`, and when a scenario file changes size the EBOOT's position table, then signs the EBOOT.
  - Phase 4, extract: `script/` holds all 3,071 texts (2,755 messages, 20 speaker names, 274 EBOOT strings, 22 system
    texts; 73,000 characters), English empty. `tools/gametext.py` made it; `dump` never overwrites a file. Roundtrip and
    coverage: `tests/test_text.py`. Where each text lives and its pointers: top of `docs/re/script.md`.
- **Know before building:** scenario files, picture entries, `lt.bin` and `pr.bin` carry a checksum the game checks, and so
  does each picture set inside an entry: `cpkx.seal()` (`docs/re/containers.md`, `docs/re/graphics.md`). `build.pack()` seals
  whole entries; whoever edits a set inside one seals that set. A stale one is a black screen. Scenario files may grow by
  whole sectors; pictures must keep their sector count (`build.py` asserts both).
- **Next:** phase 5. (1) Font: narrow glyphs or VWF; start at the callers of vaddr 0x29D98 (`docs/re/font.md`).
  (2) Teach `gametext.encode()` ASCII and make `build.py` read `script/` (today it doesn't): scenario files through
  `gametext.rebuild()` (tested on bytes, not yet run in the game), EBOOT strings moved to free space with their one pointer
  changed, system texts and the `PARAM.SFO` title in their slots. (3) Marker build, then measure every `box` for `boxes.py`.
- **`tools/batches.py`:** adapter fitted for the text format only. Still to set: pixel widths (phase 5), `HONORIFICS`, `story()` for
  the story pass and glyphs beyond ASCII (phase 6).
- **Not settled** (each marked in `docs/re/`): most opcode meanings; the load buffer size for longer scenario files (4 KB
  more per file works); the per-glyph advance code; menu chibis 1179-1187 undecoded.
- **For the release README:** players who installed the Japanese data and set Options > インストールデータ to オン must install
  again, else they see the original pictures (`docs/re/containers.md`).
- **Emulator slots:** 8 machine-wide; runs queue when other projects hold them. The full scene run took 5 minutes
  with 6 jobs on free slots, 13 when other projects held some: start it in the background, use `--only` for a part. Its log
  prints one worker at a time, so a MISS list is not the whole picture until the run ends.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) press Space and Esc in `tools/ppsspp/PPSSPPWindows64.exe` with the game
  running: its default key map is there (Space = Start), but simulated key presses did not reach the window, so a real
  keyboard is untested. Automated QA does not use this window.
