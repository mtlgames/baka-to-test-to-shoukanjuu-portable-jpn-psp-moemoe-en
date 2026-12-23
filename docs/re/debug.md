# Debug tool: game state in RAM

`tools/debug/warp.py` (its docstring has the route language) reaches every scene of `tools/debug/scenes.tsv` from a cold
boot. Everything here is verified by those scenes (flags and proof shots) unless marked. Addresses are RAM.

## Commands

| Need | Command (`python -X utf8 tools/debug/warp.py ...`) |
|---|---|
| all scenes, shots in `work/qa/warp`, states in `work/states/scenes` | `regen --jobs 6 --states work/states/scenes [--iso build/bakatest_en.iso]` |
| some of them | `regen --only "board_*,card_1?"` |
| one-off route | `run "story:5;msg:3" --out work/qa/x [--state F] [--save-state F]` |
| every string in the game's own box | `view --only "story:5,talk:3,text:*"` (units: `story:0-73`, `talk:0-9`, `text:TABLE`; `msg:0-4` = the 50 system messages, ten each) |

The visual QA tour is `tools/tour.py`: `run` shoots every scene and text of the build (`--jp`: of the original disc), `sheets`
makes the reviewers' contact sheets and the originals beside them, `cover` lists the texts no screen showed
(`docs/text_unshown.tsv` holds the accepted ones). Forcing the save list from the title leaves a stray "0" behind STORY PART:
no story is loaded there, so go through `story:N`.

States hold code and data of the build that made them: rerun `regen` with `--iso` after a rebuild.

## Main mode

u16 at `0x089730B4` current, `+2` last run, `+4` previous (where a screen returns to). Writing it switches the screen.

| Mode | Screen | Mode | Screen |
|---|---|---|---|
| 1 | boot logos | 15 | extras menu |
| 2 | title | 17 | game flow (story and match sequence) |
| 3 | story player | 19 | board |
| 4 / 5 / 6 | save / load / delete | 20 | story mode character select |
| 7 | options | 21 | free play |
| 8 | prompt: save the play results | 22 | match result |
| 11 / 12 | prompt: load / save the play so far | 23 | turn order draw |
| | | 24 | game over |

0, 9, 14, 16 show the title and 10, 13, 18 a black screen when forced from the title: not used as scenes.

## Game flow (mode 17)

Step `0x08AED0BC`, character `0x08AED0DD` (0-8), match `0x08AED0DF` (0-2). Step 6 + 3 * match starts a match, 15 the
character's ending, 16 the epilogue (scenario file 73), 17 the unlock popup. `story:N` writes N into the
`ori a0, zero, 0x49` at `0x088186A0`, so step 16 plays scenario file N. That patch stays until the next state load.

## Story player (mode 3)

`0x08AEEFEC` address of the running scenario entry, `0x08AEDEB4` bytecode position, `0x08AEDEFC` = 1 when a message is
typed out and waits for the button, `0x08AED079` = 3 instant text. The buttons are ignored while a message types.
`msg:N` copies message N to where the script waits, so the game clears the box and draws it as always. Opcode `FFEC`
plays the ending film (seen in file 73).

## Board (mode 19)

- Turn state `0x08AEF06A` (4 = turn menu), round `0x08AEF087`, held card `0x08AEF6A2`, the player's four checkpoint flags
  `0x08AEF6A4`, buy / battle state `0x08AEF0C8` (6 = pay or battle prompt, 13 = battle).
- Tiles: 64 of 20 bytes at `0x08AEF190`: +0 kind (0 start, 1-4 checkpoint, 5 card, 6 rest, 7-8 jump, 9 forced move,
  10+ equipment), +2 price, +6 jump target, +7 owner (255 none), +8 class. Changing every tile at once hangs; `land:KIND`
  changes the two next to the player.
- Chatter: `0x0885BD10` starts a conversation (character's chatter file, slot 0-84), chance per slot at `0x0893EAF0`.
  `talk:CHAR:SLOT` makes both arguments constants.

## System save in RAM

`unlock` fills CGs `0x08AEBA80`, files `0x08AEBB00` and messages `0x08AEBB20` read, sounds `0x08AECC20`, cleared routes
`0x08AED058` / `0x08AED064`, credits seen `0x08AED071`. Every scene is reached this way, so there is no save editor.

## EBOOT strings

Pointer tables at `0x0895B108` (board, tiles, cards, effects) and `0x0895B650` (extras, stages, character profiles);
the split into units is `TEXTS` in `warp.py`. Three single strings are outside it and have their own scenes: `0x0895B708`
player count (`free`), `0x0895B730` end condition (`free_rules`), `0x0895B734` turn order (`turn_order`). `tools/ebtext.py` lists the strings themselves.

## Limits

- Install (title menu, scene `title_install`) works: progress bar, 75 MB `0000.DNS` in the save folder
  `NPJH50680BAKATEST_INST`, back at the title. `warp.py` empties its own memory stick before every scene, so no scene
  runs on installed data or on a save another scene wrote. Its error dialogs (no free space) are not covered.
- Cards 13-16 and a few others can't be used from the turn menu, so their scene ends there: `view text:card` and
  `text:effect` show their name and description.
- The opening movie and boot notices are covered by the scene `boot`, one shot every 100 frames.
