# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate (not started). Last build: marker ROM, every scene reached (2026-12-23).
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
  - Phase 5, engine and marker: proportional English in every text box (`docs/re/text-engine.md`). `build.py` reads `script/`;
    `--marker` puts `id + filler` in every line without English, `--qa ID=TEXT` overrides one. Box widths: `BOX` in
    `tools/english.py`, each with a shot in `docs/boxes.tsv`; `python -X utf8 tools/english.py boxes` checks both.
- **Know before building:** scenario files, picture entries, `lt.bin` and `pr.bin` carry a checksum the game checks, and so
  does each picture set inside an entry: `cpkx.seal()` (`docs/re/containers.md`, `docs/re/graphics.md`). `build.pack()` seals
  whole entries; whoever edits a set inside one seals that set. A stale one is a black screen. Scenario files may grow by
  whole sectors; pictures must keep their sector count (`build.py` asserts both).
- **Next:** phase 6: glossary, briefs, then batches. For the translators: lines may come unwrapped (the build wraps at spaces);
  quotes are straight; story 3 lines of 352 px (about 47 letters each), chatter 2 of 216 px (about 36). Tight ones:
  tile owner 72 px and chatter name plate 70 px (given names), goal 84, yes/no 48. `banner_verb` needs its leading space
  ("'s turn" excepted); stage texts keep the `[n][n]` after the title; exam scores already read "5000pt".
- **`tools/batches.py`:** text format and pixel widths are set. Still to set: `HONORIFICS`, `story()` for the story pass (phase 6).
- **Not settled** (each marked in `docs/re/`): most opcode meanings; menu chibis 1179-1187 undecoded.
- **For the release README:** players who installed the Japanese data and set Options > インストールデータ to オン must install
  again, else they see the original pictures (`docs/re/containers.md`).
- **Emulator slots:** 8 machine-wide; runs queue when other projects hold them. The full scene run took 5 minutes
  with 6 jobs on free slots, 13 when other projects held some: start it in the background, use `--only` for a part. Its log
  prints one worker at a time, so a MISS list is not the whole picture until the run ends.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) press Space and Esc in `tools/ppsspp/PPSSPPWindows64.exe` with the game
  running: its default key map is there (Space = Start), but simulated key presses did not reach the window, so a real
  keyboard is untested. Automated QA does not use this window.
