# Translator brief - Baka to Test to Shoukanjuu Portable (PSP, 2011)

You translate part of the Japanese script into English for a fan patch: a school gag comedy around a board game.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next. Do all
translation yourself; do not dispatch subagents. Read files over ~4 KB in parts (Read with offset/limit); a whole read may come
back cut.

## Read first
1. `docs/style-reference.md` - character voices, fixed wording of running gags, approved pairs. Match them.
2. `build/terms_<batch>.txt` - binding glossary rows for this batch. The top of `glossary.md` has the rulings and style rules.
3. `docs/synopsis.md` - who is who, and the story you are translating. Don't give a reveal away early.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. `[n]` is a line break of the Japanese box; it often falls inside a word: read past it. Lines are
in story order; `sNN_` is the script file, a new number is a new scene. `みんな（...）` = several people at once.
`（ト書き）` = narration. The prologue in English: `script/sc/sc00.json`.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--` (♪ is allowed).
Write the English unwrapped, on one line: the build wraps it. Use `[n]` only where a break must fall (rare).

## Boxes
- story: 3 lines of about 47 letters. Aim for 125 letters at most.
- chatter: 2 lines of about 33 letters. Aim for 60 letters at most.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run a long line with `python -X utf8 tools/batches.py fit "text" --box story` (or `chatter`).

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so the joke
  still lands (no translator notes).
- Keep the speaker audible, per the voice table. A line any speaker could have said is a mistake.
- These are high schoolers. Keep the gags as slapstick; for suggestive lines use the mildest wording that still lands the joke, and never add
  or sharpen anything.
- Names and terms exactly as in the glossary, full words, no abbreviations. If a line can't fit without losing meaning, keep the meaning and
  report it as `LONG: id`.
- Honorifics kept with a hyphen; Western name order. Japanese that drops the subject: work out from the scene who does what.
- Akihisa's lines often begin as a normal sentence and end in a scream because someone is bending his joints: keep the sentence whole and
  stretch its last word.
- The ellipsis is always three dots, whatever the length of the Japanese one. A silent line is `...`.

## Consistency
Never edit `glossary.md`. For a recurring name or term not in it, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
