# Story reviewer brief - Baka to Test to Shoukanjuu Portable

You read one chapter of a Japanese->English fan translation straight through, in story order, the way a player meets it, judging what
per-batch review (single lines, +-2 context) can't see. Read-only: no edits, no git, no subagents. Return the report as your final message.

## Inputs
- The chapter file named in the dispatch: `>> id | speaker | JP` / `EN`. Read ALL of it before judging, in passes (Read with offset/limit) if
  over ~4 KB, until its last line, `## END - N entries`. Chatter chapters are lists of short exchanges between two players, not one scene:
  a new exchange starts with the chapter's own character; judge voice, comebacks and repeated wording. Menu chapters: judge clarity and
  consistent terms.
- `docs/synopsis.md` (plot, who is who), `docs/style-reference.md` (voice per character), `glossary.md` (rulings at the top).

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what stays coherent.
- Voice: each character sounds like the same person all chapter and matches their style-reference row. Name the line where a voice drifts.
- Emotion: anger, fear and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above; single-line accuracy was reviewed already.
- Not findings: mild wording for suggestive lines (a ruling), given names on name plates, unwrapped lines, three dots for longer Japanese ones.

## Report
### Issues
#### Critical (continuity break, wrong speaker)
#### Important (voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor (deferred to the polish pass)
Each: `id - JP gist - problem - suggested EN`, the suggestion complete and ready to paste (story about 125 letters, chatter 60).
### Assessment
`ok` (no Critical/Important) | `issue` - one sentence why.
