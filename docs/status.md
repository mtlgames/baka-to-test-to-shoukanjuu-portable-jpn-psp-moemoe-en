# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (not started). Last build: unmodified copy of the disc (2026-12-23).
- **Done:** phase 0, setup: tools, hooks, build/check/smoke commands, headless emulator proven on the original disc
  (boot and input). Cold boot -> title is `tools/routes/boot.txt`.
- **Next:** phase 1. Seen on the disc so far (not analysed): `PSP_GAME/USRDIR/DATA/` holds `sc.cpk` (1.1 MB, likely
  script), `union.cpk` (74 MB), `vo.cpk` (97 MB), `lt.bin`, `pr.bin`, movies `op.pmf`, `ed.pmf`, `MOV_PR.pmf`;
  `PSP_GAME/INSDIR/0000.DNS` (75 MB, PGD) is probably the install copy of `union.cpk`; `EBOOT.BIN` is encrypted (`~PSP`).
  The opening movie has kanji name cards.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) press Space and Esc in `tools/ppsspp/PPSSPPWindows64.exe` with the game
  running: its default key map is there (Space = Start), but simulated key presses did not reach the window, so a real
  keyboard is untested. Automated QA does not use this window.
