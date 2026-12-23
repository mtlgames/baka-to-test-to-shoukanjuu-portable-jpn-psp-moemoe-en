# Baka to Test to Shoukanjuu Portable English translation

Unofficial English fan translation of **Baka to Test to Shoukanjuu Portable** (PSP, Enterbrain, 2012): the source text
and tools that build the patch. This repository holds no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Story: nine routes and the epilogue | Translated |
| Chatter and messages on the board | Translated |
| Menus, cards, profiles, extras | Translated |
| Title screen, menus and banners drawn as pictures, game icon | Redrawn in English |
| Opening, prologue and ending movies | Redrawn in English |
| Staff roll | Translated |
| Voices | Japanese |
| Save, load and install dialogs of the PSP itself | In the language set on the PSP or emulator |

Tested in PPSSPP, not on a real PSP.

## Playing it

The patch is an `.xdelta` file for this dump (NPJH-50680): 399,179,776 bytes, CRC32 `69B28095`,
MD5 `e9a05f27b4d40d453f7f534ffb9b65f8`, SHA-1 `27335cf0d27f580b0b08ba2aef88004cbdbf8d0f`.
How to apply it and what to know before playing: [docs/zip/README.md](docs/zip/README.md), the README of the release zip.
Start the patched game from a cold boot: savestates of the Japanese game bring its Japanese text back. If you installed the
Japanese game data and use it (Options > Installed Data: On), install it again.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text of the game, Japanese and English. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain. |
| `tests/` | pytest suite (disc-dependent tests skip when the disc image is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+ (`pip install numpy pillow pycryptodome pyeboot pytest unicorn ziglang`; ziglang compiles the text code in
`tools/vwf.c`), `ffmpeg` with libx264 on the PATH (for the movies), and your own dump of the Japanese game (NPJH-50680).

```sh
git clone https://github.com/mtlgames/baka-to-test-to-shoukanjuu-portable-jpn-psp-moemoe-en
cd baka-to-test-to-shoukanjuu-portable-jpn-psp-moemoe-en
# copy your dump to: rom/Baka_to_Test_to_Shoukanjuu_Portable_JPN_PSP-MOEMOE.iso
#   (the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py                          # -> build/bakatest_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text belongs to its publisher and is included only so the
translation can be checked against it. Baka to Test to Shoukanjuu is (c) Kenji Inoue / Enterbrain; this project is not
affiliated with them. Do not share patched disc images.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
