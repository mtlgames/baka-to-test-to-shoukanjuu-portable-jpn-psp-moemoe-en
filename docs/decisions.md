# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 are the owner's standing answers, given in the run prompt.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-23 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-23 | Romanization source for names | official, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-23 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-23 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work before shortening. |
| D5 | 2026-12-23 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards); the Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-23 | Specs and plans | need approval, pre-approved | Pre-approved: go through every checkpoint without asking. |
| D7 | 2026-12-23 | Existing saves or savestates | - | None: build the debug tool. |
| D8 | 2026-12-23 | Review agent | agent:model:effort | `claude:claude-opus-5-6:high` through `review_agent.py`. |
| D9 | 2026-12-23 | Publishing | - | Commit and push to main at each phase end. Never `gh release create`, never change repo visibility; the run ends at a built, verified release zip. |
| D10 | 2026-12-23 | When does the story polish stop? (decided by the agent, pre-approved) | every suggestion, a set number of rounds | After three rounds: each new review brings up new matters of taste and some undo the round before. The last round fixed the one Important finding and what was wrong or unclear; the rest is marked "Left: D10" in `docs/polish.md`. |
| D11 | 2026-12-23 | The release patch carried 27.2 MB of its own, over `patchaudit.py`'s 16 MB (decided by the agent, pre-approved) | raise `MAX_CARRY_MB`, which the skill leaves to the owner; encode the redrawn movies smaller; leave movies in Japanese | Encode smaller: `FINEST = 24` in `tools/pmf.py` takes the opening and ending from about 20 MB to 9 MB (36 and 32 dB against the drawn frames, 39 and 34 before; no difference seen side by side). The frames are padded with zeros instead of filler NALs, whose 13.6 MB of FF bytes were counted too. Now 14.9 MB; the limit stays at 16. The patch still holds re-encoded footage of the three movies: where words are part of the picture, the frames can't be patched without it. |
