# Gotchas for the skill

One line each: reference file it belongs in, then the fact.

- `emulator-qa.md` (PPSSPP): one smoke run hung at the entry point (exit 124 after 339 s, no shots, `ppsspp.log` only the "breaking at the entry point" line) while 8 other emulators were running; the same image passed on the next run. Cause not found. Rerun once before suspecting the build.
- `emulator-qa.md` (`--selfcheck`): the default press at frame 900 lands on boot logos that ignore input and reads as a failure; `--frames 1500 --mash-key start` passed.
- `setup.md`: PPSSPP v2.0.2's window ignored keys sent with `keybd_event`, even Esc for its own menu, so the GUI keyboard check needs a person.
- `emulator-qa.md` (PPSSPP warps): the memory stick outlives a state load, so a save or data install written by one scene changes the next ones (an installed copy may replace the build's files); empty `<out>/memstick/PSP/SAVEDATA` before each scene.
- `SKILL.md` Step 0: harnesses run `status.json` checks through the system shell, where `$SKILL` and `$(...)` don't expand on Windows; `tools/run_skill.py SCRIPT ARGS` works from any shell.
