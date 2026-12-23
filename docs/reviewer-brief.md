# Translation reviewer brief - Baka to Test to Shoukanjuu Portable

You review one part of a Japanese->English fan translation: a school gag comedy around a board game. Read-only: no edits, no git, no
subagents. The check tool already enforced ids, control codes, encoding, width, glossary spellings: judge translation quality. Return the
report as your final message; the controller saves it.

## Inputs
- The pairs file named in the dispatch: every entry as `>> id | JP` / `EN`, with +-2 context lines. Read ALL of it, in passes (Read with
  offset/limit) if over ~4 KB, until its last line, `## END - N entries`; state N in your report. `[n]` in the Japanese is a line break, often
  inside a word. Speakers: `script/sc/scNN.json`, only if a line is unclear.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (voices, wording of running gags), `docs/synopsis.md` (plot).

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the Japanese and say what it means.
- Consistency: glossary names and terms; one wording per running gag; how characters address each other.
- Jokes and wordplay that lost their punch; stock phrases that read awkwardly in English.
- Voice, against each speaker's row: a line any speaker could have said, where the Japanese has a marked voice, is a finding.
- Naturalness: calques, stiff phrasing.
- Not findings: mild wording for suggestive lines (a ruling), given names on name plates, unwrapped lines, three dots for longer Japanese ones.

## Report
### Issues
#### Critical (meaning reversed, wrong speaker)
#### Important (clear mistranslation, inconsistency, voice flattened, joke dead)
#### Minor (style)
Each: `id - JP gist - problem - suggested EN`, the suggestion complete and ready to paste. Story boxes hold about 125 letters, chatter 60.
### Assessment
Approved | Needs fixes - one sentence why.
