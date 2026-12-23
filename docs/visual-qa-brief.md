# Visual-QA reviewer brief - Baka to Test to Shoukanjuu Portable

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- Optional: the original ROM's sheets (`work/qa/tour_jp/`, same ids) and `glossary.md`.

## How to look
- Read each sheet whole first. If you can't read a line letter by letter, the sheet is too small: `issue`
  "unreadable at sheet scale", so it gets re-shot, rather than a guess at the text. Where text is small, zoom into it with
  `python -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>/<your chunk>/crop.png` and read that. Keep every file you write in
  your chunk's own folder: parallel reviewers overwrote each other's helper scripts in a shared one.
- When something looks wrong, open the same id from `tour_jp/` (`sheet.py EN.png --compare JP.png`). If the
  original shows the same thing, it is the game's own behaviour: `ok`, with a note.
- Zoom into every Yes/No prompt, selection box, menu row and speech bubble: a few pixels of misalignment don't show
  at sheet scale. To measure one: `python -X utf8 $SKILL/scripts/inkbox.py SHOT.png x,y,w,h`.

## Judge
An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label, a bubble;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line;
- an empty box where text belongs;
- layout a player reported after release, every one passed by sheet reviewers: a cursor or icon covering a letter;
  two choices joined on one line or under one cursor; a page whose first row is blank; text left over from the
  previous entry or screen (a name plate or line end not erased); a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a list whose entries open a detail view (mail, quest, item or card description, log page) with no opened entry
  on the sheet: the tour never showed that box, so nobody has checked it (`issue`: "detail view not toured");
- a name that differs from `glossary.md`.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor"
or "nit" is never a reason for `ok`: a systematic defect is the most important kind to report.

Standing non-bugs, `ok` (the controller adds the game's own below):
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a map or scene still loading after a warp;
- anything identical in the original's sheet.
- sheets `story_*` and `talk_*`: the string viewer shows each message over one fixed picture, so the face or the background
  doesn't fit the line; judge the box only. In `talk_*` the dimmed bubble is the line before;
- sheets `text_*`: the viewer puts one string into every row of a list or window, so repeats are the tool's; the garbage
  pattern behind the boxes of `text_msg` too;
- `prompts*` and `cg_*`: the debug tool forces the prompt or picture; "Shoot / Exit" and the © line belong to the
  screenshot screen;
- the names in option and character lists are given names on purpose (they don't fit in full); the © line at the bottom;
- "Move 0 more", "1 Lap Clear!" whose letters drop in one by one, letters of a banner still fading in;
- English that stays English in the original (PLAYER, VS, START, GAME OVER, STAGE RESULT, SAVE, LOAD, OPTION, min, max);
- the opening film (`boot`): the title logo is Japanese only on spinning cards for a frame; pale names on the floor;
- the publisher's logo 角川書店 at the start (`boot`);
- `film_*`: one scene filmed over several sheets, so a sheet can stop in mid-battle; the original's frames don't line up with ours;
- the subject on a CHECK POINT star is drawn at random each match, so it can differ from the original's shot; the paler
  shape behind it is part of the star in the original too;
- the board chatter bubble has one fixed width in the original too, so a short line leaves its right side empty;
- the minimap panel covers and dims the squares behind it, as in the original; the panels' status tags (Card, Skip, Buy, Battle,
  FREE, x2) are too small in `card_use`: judge them in `card_tags`; the subject labels: judge them in `subjects`;
- wording: the text was reviewed in phase 6. Report a line only when it is broken or misspelt, not when you'd phrase it better.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
