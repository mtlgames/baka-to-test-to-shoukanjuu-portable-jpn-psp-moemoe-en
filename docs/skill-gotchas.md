# Gotchas for the skill

One line each: reference file it belongs in, then the fact.

- `emulator-qa.md` (PPSSPP): one smoke run hung at the entry point (exit 124 after 339 s, no shots, `ppsspp.log` only the "breaking at the entry point" line) while 8 other emulators were running; the same image passed on the next run. Cause not found. Rerun once before suspecting the build.
- `emulator-qa.md` (`--selfcheck`): the default press at frame 900 lands on boot logos that ignore input and reads as a failure; `--frames 1500 --mash-key start` passed.
- `setup.md`: PPSSPP v2.0.2's window ignored keys sent with `keybd_event`, even Esc for its own menu, so the GUI keyboard check needs a person.
- `emulator-qa.md` (PPSSPP warps): the memory stick outlives a state load, so a save or data install written by one scene changes the next ones (an installed copy may replace the build's files); empty `<out>/memstick/PSP/SAVEDATA` before each scene.
- `platform-psp.md` (CPK): a second game keeps (first sector, sector count) tables per CPK in the EBOOT and ignores the ITOC: longer entries hung on load. Search the ELF for the entries' sector counts before the first resize.
- `platform-psp.md` (`cpk.py`): `rebuild_itoc` divides by zero when the ITOC's DataL or DataH table is empty (no-value columns, row length 0). Fixed in this repo's `tools/cpk.py` `_subtable`; the skill's copy still has it.
- `platform-psp.md` (PGD install): some games read the installed copy only while an option is on (off by default here), so check with a broken installed file, not by assumption.
- `SKILL.md` Step 0: harnesses run `status.json` checks through the system shell, where `$SKILL` and `$(...)` don't expand on Windows; `tools/run_skill.py SCRIPT ARGS` works from any shell.
- `platform-psp.md`: a decrypted EBOOT that is a PRX (program header 0x700000A0) lists every pointer in its relocation table, lui/addiu pairs included: use it for the string coverage test instead of scanning for kana. It showed a text recon had missed: strings stored as font glyph numbers.
- `platform-psp.md` (`pgd.py`): one CMAC object per block is most of the build time of a 75 MB PGD; advancing all blocks together with numpy and one ECB cipher gives the same table (two builds: 14 s before, under 6 s after). Done in this repo's `tools/pgd.py` `block_macs`.
- `platform-psp.md` (`pmf.py`): `swap` needs every frame no bigger than the original's. x264 with a quantizer per frame (`zones=i,i,q=N`, the keyframe by `-crf`, no B frames, no mbtree) searched until each frame fits redraws a whole PMF; `-qp` clamps the zones. This repo's `tools/pmf.py` has `encode()` and `replace()`.
- `pipeline.md` (`batches.py`): `chapters` wrote a file for a synopsis section with no `scripts:` line, which no reviewer can pass; this repo's copy deletes it.
- `translation.md` (story pass): a fresh reviewer finds new Minors on every round, some against the round before. Set the number of rounds beforehand.
- `graphics.md` (8bpp textures without a known palette): don't letter with a ramp of indexes between the original's darkest and lightest one; other colours can lie between them. If the palette can't be found, build test images with every index painted into the texture and read colour and alpha off the screen (two backgrounds give the alpha), then draw by nearest colour. A test that English uses only indexes the original used in those cells catches it.
- `pipeline.md` (`batches.py`): when `script/` is unwrapped and the build wraps it, `stub()` sees one line and never fires (95 orphans passed); lint what the build stores. Balanced wrap breaks at more hyphens: keep `-san`, `-kun` and stutters (`W-Wait`) whole.
- `emulator-qa.md` (`qa_gate.py init`): the default glob `*sheet*.png` adds no new sheet from a folder named `sheets` whose files are not; the gate counted half of them without a word. Pass `--glob "*.png"` and compare its count with the folder's.
- `emulator-qa.md` (`vqa.py`): it zooms and pairs every image, one by one, before the first reviewer call: over 10 minutes for 335 sheets. Run one process per chunk.
- `emulator-qa.md` (string viewers): a viewer that reads a fixed number of words per message takes the longer English for an empty slot and skips it; only `textcover.py` showed it.
- `fonts.md` (VWF): whatever the game centres by cells leaves English up to half a cell off, and visual reviewers flag every one. Patch windows, titles and name plates to pixel widths in phase 5.
- `platform-psp.md` / `patchaudit.py` (PMF): filler NALs that pad re-encoded frames are FF bytes, so the audit counts them as carried data (13.6 of 28.3 MB here); pad with zero bytes (Annex B trailing_zero_8bits), and don't let the quantizer search go finer than about 24 to fill the room.
- `assets/release.py`: xdelta3 `-C 8,1,4,65536,8192,1024,1024` had written 1.8 MB of this 400 MB PSP disc after 15 minutes of CPU; plain `-9` takes one minute and passes `patchaudit.py`.
- `assets/release.py`: a zip README under `docs/release/` is caught by the template's `release/` ignore rule and never committed; this repo uses `docs/zip/`.
- `emulator-qa.md` §Agent playtest (PSP, no cheat hook): poke the near-win into RAM once with the warp tool, save a state per match, and start one `play.py` session from each: the route from every match's end to the next board plays without pokes.
- `emulator-qa.md` §Agent playtest: playtesters running side by side share one scratchpad and overwrote each other's helper script four times; tell each to keep helpers in its own session folder.
- `pipeline.md` §Release: write "release done" in `docs/status.md` only after `release.py` exits 0; a session that wrote it beforehand died mid-tour and left a status naming a zip that did not exist.
- `human-qa.md` "PSP is out": it needs no Lua. PPSSPP's F2 quick save writes a state and a screenshot; a file watcher (`tools/pspqa.py`) files each press, and PPSSPPHeadless loads the state of the GUI v2.0.2.
