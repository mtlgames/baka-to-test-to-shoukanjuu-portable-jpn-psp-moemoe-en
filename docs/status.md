# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: 1.1 published 2026-12-24 (D13). It replaces 1.0 (never published) and differs in 13 dialogue
  lines (D12). `release/BakaTest_Portable_EN_v1.1.zip` passed every gate of `tools/release.py`. Build SHA-1
  57be3f76f1b3fa17102f631adb2dd0659b5e286e; all 228 scenes and 98 text units were shot on that build. The phase 9 check in
  `docs/status.json` still says `--version 1.0` (a passed check is never edited): run it with a new version instead.
- **Next:** bug reports (GitHub issues). Publishing another version needs the user's word again. After any change:
  build, re-tour what changed, `qa_gate.py`, then `python -X utf8 tools/release.py --version X.Y` with a new version.
- **After `clean.py`:** `build/`, savestates and QA shots may be gone; it says how to get each back. The user plays with
  `tools/pspqa.py` (F2 files a report).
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
  - Phase 6, translate: all 3,071 texts, each batch reviewed, all 22 chapters passed by a story reviewer
    (`work/qa/story/`), `docs/polish.md` ticked. Fix text with a TSV and `tools/batches.py fix FILE` (one bad line rejects the whole
    file), then `tools/review.py story` reviews the chapters that changed. Don't reopen matters of taste (D10).
    Every picture, the console menu's pictures (`tools/gfx_xmb.py`) and the three movies are drawn in English. `tools/build.py` draws
    a movie again when its inputs change (`tools/gfx_movies.py`, about 4 minutes for the opening; needs `ffmpeg` with libx264
    on the PATH) and keeps it in `work/movies/en/`, outside git: it is the game's own footage.
  - Phase 7, insert, fit, check: `tests/test_build.py` proves the build changes only what it should and reads every text back
    from the built disc: no Japanese left in messages, EBOOT strings, system texts or title. Fixed: pink and blue specks in the title's
    © line and in the P2 and P3 button prompts (`PAL_P2`-`PAL_P4` in `tools/sysmsg.py`). `english.wrap()` balances the lines
    (as few as fit, broken at the narrowest width that keeps that number; never inside Himeji-san or W-Wait), and the lint
    judges the wrapped lines. Changing the wrap makes every QA sheet out of date.
  - Phase 8, QA: `tools/tour.py` shoots all 228 scenes and 98 text units and makes the sheets; `cover` shows every string was on
    screen but 22, waived in `docs/text_unshown.tsv` (words drawn as pictures, texts of the PSP's own dialogs, seen by nobody: they
    need a failed save or load). Found and fixed: centring by whole cells (board windows, card, tile, stage and profile titles, name
    plates), the j's gap, the options row, save date, exam score box, "Skip a Turn", "CARD GET!" and "Lap Clear!" banners, status
    tags, book cover, install window. Prompt boxes measured with `inkbox.py`; maxed values are scenes `stress_board`, `stress_result`.
    After a fix: `tour.py run` and `sheets`, `qa_gate.py init work/qa/manifest.tsv work/qa/tour/sheets --glob "*.png" --build
    build/bakatest_en.iso` (the default glob misses these sheets), `todo --out-dir`, and one `vqa.py` run per chunk side by side
    (one run prepares its images one by one: 335 sheets take over 20 minutes before the first answer). Scenes and text views
    can be shot at the same time (`tour.py run --only "*"` beside `warp.py view --out work/qa/tour/en/view`).
  - Phase 9, release: `tools/release.py` gates, patches, re-applies and audits (movies are encoded so that the patch carries under
    16 MB, D11). All nine routes, a new player's start, the finale and Japanese saves were played by agents with `play.py`; findings
    and rulings in `docs/bugs.md`. These sessions ran on a build before the last wording and picture fixes.
- **Not settled** (each marked in `docs/re/`): most opcode meanings; menu chibis 1179-1187 undecoded.
- **For the release README:** players who installed the Japanese data and set Options > インストールデータ to オン must install
  again, else they see the original pictures (`docs/re/containers.md`).
- **Emulator slots:** 8 machine-wide; runs queue when other projects hold them. The full scene run took 5 minutes
  with 6 jobs on free slots, 13 when other projects held some, over 30 when they held all (give it a 2-hour limit): start it in the background, use `--only` for a part. Its log
  prints one worker at a time, so a MISS list is not the whole picture until the run ends.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) press Space and Esc in `tools/ppsspp/PPSSPPWindows64.exe` with the game
  running: its default key map is there (Space = Start), but simulated key presses did not reach the window, so a real
  keyboard is untested. Automated QA does not use this window.
