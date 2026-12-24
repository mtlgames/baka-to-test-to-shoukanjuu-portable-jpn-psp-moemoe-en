# Bugs

Reports of the agent playtest on the release candidate (2026-12-23/24, image SHA-1 e1a72661). Names below are
sessions and steps (`rN_*` = route of character N, `n_*` = a new player's start, `e_*` = finale and extras); their shots,
saves and reports were deleted after the 1.1 release.

## Fixed

- [x] r0_b 0007, r1_b 0011, r2_b 0009, r3_b 0008, r4_c 0008, e_a 0009 - the banner at the end of a match said "Time's Up!" although
  somebody had reached the target GP: now "Match Over!", true for both endings.
- [x] r0_a 0034 - move counter with two digits: "Move 10more". "more" sits further right.
- [x] r0_a 0030, r3_a 0023 - System menu: "Back to Title" filled its whole button. The menu's letters are smaller.
- [x] r3_a 0040 - "What now?": "Buy Out" was cut at the top, "Do Nothing" wider than its button. Smaller letters.
- [x] r0_a 0045, r4_b 0008, r5_a 0029, n_a 0061 - "Your score went down" also when a rival took the exam: now "The score went down / up".
- [x] r0_a 0042, r2_c 0003 - "3610 pts", then "5000pt → 3610pt": "pt" in both.
- [x] r2_c 0007 - "The exam subject will be High School: Biology from now on": no colon any more.
- [x] r2_d 0025 - unlock popup: wide gap after the name.
- [x] n_a 0051 - System > Restart asked "Start the game over?" but restarts the match: "Start the match over?".
- [x] e_a 0062 - leaving the load list: "Stop checking the data?" is now "Stop checking for data?".
- [x] n_a 0028 - the rules movie named two stages otherwise than the map list: now "hallways" and "school gate".
- [x] r0_a 0015 - Shoko used a contraction ("I won't lose").
- [x] visual review, `boot__01` - opening movie, the BAKA, TEST and BEASTS cards: characters flying past were missing or had holes, and
  a thin green line of the old letters showed. `in_front()` in `tools/gfx_op.py` now compares each frame with a clean one.

## Ruled: not changed

- r0_a 0012, r2_a 0013 - "No joint locks!": the space before the j looks wide. It is the letter's shape: its hook reaches to the left below the
  line, the stem stands where it should. After letters the engine already moves the j closer.
- r3_a 0014 - "Class / 2-F" broken over two lines: an ordinary line break.
- r5_a 0013 - name plate "Both" for Akihisa and Hideyoshi: both names don't fit in the plate (`docs/polish.md`).
- n_a 0080 - "Water Cooler" for a hot-water pot: the Japanese says 給水器.
- r2_c 0012 - the story names other opponents than the board has: so does the Japanese text; the build doesn't touch who plays.
- e_a 0018 - about 13 seconds of black before the epilogue: the original takes as long to the first line (820 frames, both measured).
- n_a 0052 - System > Screenshot saves nothing and says nothing: the original does the same in this emulator.
- r8_a 0042 - red "Battle" tag while the Battle Ban card runs: the original's tag also names only what is banned (召喚).
- r4_a 0031 - System > Screenshot: the copyright line covers the "SELECT Show Goal" bar: the same in the original.
- No turn order draw before story matches: the build doesn't touch the game flow; it comes in free play.
- Black or lost calls with exit 124: the machine was busy; the same call went through again.
