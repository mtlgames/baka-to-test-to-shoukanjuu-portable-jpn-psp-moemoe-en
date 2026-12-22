# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool (not started). Last build: unmodified copy of the disc (2026-12-23).
- **Done:**
  - Phase 0, setup. Cold boot -> title is `tools/routes/boot.txt`.
  - Phase 1, recon: `docs/re/` covers containers, script, font, graphics survey and free space. Start with
    `python -X utf8 tools/cpkx.py recon`, which fills `work/`. Read the script with `tools/scdump.py N`, render pictures
    with `tools/unpics.py`.
- **Know before building:** scenario files, picture entries, `lt.bin` and `pr.bin` carry a checksum the game checks, and so
  does each picture set inside an entry: `cpkx.seal()` (`docs/re/containers.md`, `docs/re/graphics.md`). A stale one is a
  black screen.
- **Next:** phase 2, ways to reach each scene. `tools/pspdbg.py` plays a route, dumps RAM, saves states and logs memory
  access; `scene_states.py` doesn't cover PSP. Script state is at vaddr 0x18ABE8 and the current scenario file at RAM
  0x09816000 in the prologue: a jump by file number looks possible from there (not tried). Then phase 3, identity build:
  CPK tables re-encrypted, trailers, `0000.DNS` re-encrypted from the new `union.cpk`.
- **Not settled by recon** (each marked in `docs/re/`): most opcode meanings; the load buffer size for longer scenario
  files; whether the game prefers an installed `0000.DNS`; the per-glyph advance code; menu chibis 1179-1187 undecoded; edited
  `sc.cpk` and `lt.bin` not yet seen on screen.
- **Emulator slots:** runs queue for minutes when other projects hold the 8 machine-wide slots; start them in the
  background. Under that load a 300 s run can time out (exit 124) during the opening movie: raise the timeout.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) press Space and Esc in `tools/ppsspp/PPSSPPWindows64.exe` with the game
  running: its default key map is there (Space = Start), but simulated key presses did not reach the window, so a real
  keyboard is untested. Automated QA does not use this window.
