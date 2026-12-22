# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build (not started). Last build: unmodified copy of the disc (2026-12-23).
- **Done:**
  - Phase 0, setup. Cold boot -> title is `tools/routes/boot.txt`.
  - Phase 1, recon: `docs/re/` covers containers, script, font, graphics survey and free space. Start with
    `python -X utf8 tools/cpkx.py recon`, which fills `work/`. Read the script with `tools/scdump.py N`, render pictures
    with `tools/unpics.py`.
  - Phase 2, debug tool: `tools/debug/warp.py` reaches the scenes of `tools/debug/scenes.tsv` from a cold boot (every
    scenario file, match, menu, prompt, card, tile event, battle, credits), proves each by RAM flags, shoots it and saves a
    state. `view` shows story messages, board chatter and EBOOT strings in the game's own box. `docs/re/debug.md`.
- **Know before building:** scenario files, picture entries, `lt.bin` and `pr.bin` carry a checksum the game checks, and so
  does each picture set inside an entry: `cpkx.seal()` (`docs/re/containers.md`, `docs/re/graphics.md`). A stale one is a
  black screen.
- **Next:** phase 3, identity build: CPK tables re-encrypted, trailers, `0000.DNS` re-encrypted from the new `union.cpk`.
  Then `warp.py regen --iso build/bakatest_en.iso` as its emulator proof.
- **Not settled** (each marked in `docs/re/`): most opcode meanings; the load buffer size for longer scenario files; whether
  the game prefers an installed `0000.DNS`; the per-glyph advance code; menu chibis 1179-1187 undecoded; edited `sc.cpk` and
  `lt.bin` not yet seen on screen. Install itself works in the headless emulator (scene `title_install`), so whether the
  game prefers the installed copy can be tested there.
- **Emulator slots:** 8 machine-wide; runs queue when other projects hold them. The full scene run took 5 minutes
  with 6 jobs on free slots, 13 when other projects held some: start it in the background, use `--only` for a part.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) press Space and Esc in `tools/ppsspp/PPSSPPWindows64.exe` with the game
  running: its default key map is there (Space = Start), but simulated key presses did not reach the window, so a real
  keyboard is untested. Automated QA does not use this window.
