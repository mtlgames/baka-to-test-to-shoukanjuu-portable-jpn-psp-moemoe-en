# Baka to Test to Shoukanjuu Portable - English translation v{VERSION}

Unofficial English fan translation of Baka to Test to Shoukanjuu Portable (PSP, Enterbrain, 2012). This zip holds only a
patch: you need your own dump of the Japanese game. Please do not share patched disc images.

## What is translated

| Part | Status |
|---|---|
| Story, all nine routes and the epilogue | English |
| Chatter and messages on the board | English |
| Menus, cards, profiles, extras | English |
| Pictures with text, title screen, game icon | English |
| Opening, prologue and ending movies | English |
| Staff roll | English |
| Voices | Japanese |
| Save, load and install dialogs of the PSP itself | in the language set on your PSP or emulator |

## How to patch

The dump must match this:

    {BASE}

Apply the `.xdelta` file to it with any xdelta3 program (Delta Patcher, xdeltaUI, or the command line):

    xdelta3 -d -B 400000000 -s original.iso BakaTest_Portable_EN_v{VERSION}.xdelta patched.iso

The result must be:

    {PATCHED}

## Before you play

- Start the patched game from the beginning (a cold boot). Savestates made with the Japanese game bring its Japanese text and
  pictures back. The game's own saves are fine: one made in the middle of a story with the Japanese version went on at the
  same line in English.
- If you installed the game data to the memory stick with the Japanese version and use it (Options > Installed Data:
  On), choose Install in the title menu again, or you will see the original Japanese pictures.

## Tested with

PPSSPP. Every line of the story and every menu was looked at there. Not tested on a real PSP.

## Known issues

None known. Please report what you find:
https://github.com/mtlgames/baka-to-test-to-shoukanjuu-portable-jpn-psp-moemoe-en/issues

## Credits

Translation, tools and graphics: minhnhattonthat, with extensive AI assistance (Claude by Anthropic). Fonts: M PLUS Rounded
1c, Alfa Slab One, Lilita One, Patrick Hand and the others listed in the project's `docs/fonts.md`, all under the SIL Open
Font License.

Baka to Test to Shoukanjuu is (c) Kenji Inoue / Enterbrain. This project is not affiliated with them.
