# Baka to Test to Shoukanjuu Portable English translation

Unofficial English fan translation of **Baka to Test to Shoukanjuu Portable** (PSP, Enterbrain, 2012): the source text
and tools that build the patch.

**Work in progress: there is no playable patch yet.** Progress is in [docs/status.md](docs/status.md). This repository
holds no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

| Part | Status |
|---|---|
| Dialogue / story | Translated and reviewed, not yet tested in the game |
| Menus, system messages | Translated and reviewed, not yet tested in the game |
| Title screen, logos, graphics with text | Redrawn, not yet tested in the game |
| Opening and ending movies | Redrawn, not yet tested in the game |

## What's here

| Path | What it is |
|---|---|
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain. |
| `tests/` | pytest suite (disc-dependent tests skip when the disc image is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched ISO

Needs Python 3.12+ (`pip install numpy pillow pycryptodome pyeboot pytest unicorn ziglang`; ziglang compiles the text code in `tools/vwf.c`) and your own dump of the Japanese game (NPJH-50680).

```sh
git clone https://github.com/mtlgames/baka-to-test-to-shoukanjuu-portable-jpn-psp-moemoe-en
cd baka-to-test-to-shoukanjuu-portable-jpn-psp-moemoe-en
# copy your dump to: rom/Baka_to_Test_to_Shoukanjuu_Portable_JPN_PSP-MOEMOE.iso
#   (399179776 bytes, SHA-1 27335cf0d27f580b0b08ba2aef88004cbdbf8d0f; the build refuses any other dump, see rom.sha1)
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
