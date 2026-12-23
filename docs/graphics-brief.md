# Graphics brief - Baka to Test to Shoukanjuu Portable (PSP)

You redraw Japanese text drawn as graphics (banners, plates, menu sheets) in English for a fan patch. Work only on the
pictures named in your dispatch. Do all the drawing yourself; do not dispatch subagents.

## Read first (files over 4 KB come back as a stub: read them in parts of 60 lines with offset/limit)
1. `docs/re/graphics.md`, the survey rows of your pictures: what they say and where they show.
2. `tools/gfx.py`, its docstring: `gfx/GROUP.tsv` rows -> `gfx/out/PICTURE.png`. Pilots to copy: `gfx/title.tsv`,
   `gfx/options.tsv`, and their styles in `tools/gfx_styles.py`.
3. `glossary.md` (grep your terms): names and terms exactly as there. Honorifics kept, Western name order. The board terms
   also stand in `script/eboot.json` and `script/system.json`: a label must say what the text boxes say.

## How the pictures work
- Picture `ENTRY_SET` is `work/pics/ENTRY_SET.png` (Japanese, on a grey-blue ground where transparent), indexed with a fixed
  palette of 256 colours. You can't add colours: pick fills that the palette has (the tool maps to the nearest).
- The game cuts sprites out of a texture by the tables in the EBOOT: `python -X utf8 tools/atlas.py show TABLE
  work/pics/PIC.png OUT.png 2` draws each sprite with its number. Tables: 12 = 1149, 18 = 1147, 24 = every set of 1152, 35 = 1150
  and 1151, 43 = every set of 1160, 101 = 1157, 110 = 1158, 112 = 1172; `atlas.py list` shows the rest. One table serves all the
  sets of an entry, so a sprite number belongs to the set where its cut-out makes sense. In Python: `atlas.sprites(elf, table)`
  gives `(w, h, shown w, shown h, u, v)` with `elf = open("work/eboot.elf", "rb").read()`.
- **Your text must stay inside the sprite that shows it.** Where the English needs more room, first look for free space inside
  the sprite; then give the sprite a bigger rect through the `sprites` column (it can point at an empty part of the same
  texture). The game keeps the sprite's top-left position on screen, so a wider one grows to the right: say in your
  report which sprites grew and by how much, so that it can be checked in the game.
- Some labels are built from several sprites side by side ("Turn" + digits). Keep the order the game draws them in.
- Labels often come in pairs (white and brown, lit and dim): draw both, on the same baseline.
- `python -X utf8 tools/gfx.py runs PIC 3` lists the ink rectangles of a picture.

## You may write only
- `gfx/GROUP.tsv` (your group's name), `gfx/out/PICTURE.png` through `tools/gfx.py draw GROUP`, styles in
  `tools/gfx_styles.py` under a comment with your group's name (others edit it too: if an Edit says the file changed,
  re-read it and retry), and `tools/gfx_GROUP.py` if a picture needs painting the shared tool can't do (text on artwork: it
  must write `gfx/out/PICTURE.png`, indexed, same size and palette, and be re-runnable from `work/pics` and `work/un`).
- Scratch pictures go in `work/gfx/GROUP/`. Don't edit `tools/gfx.py`, the build, `glossary.md` or another group's files; don't
  run the build or an emulator; don't commit. Needed changes to shared code go in your report.
- TSVs: the columns are tab-separated and may be empty; write the file whole with the Write tool. No heredocs or `sed -i`
  on source files (a hook blocks them).

## Style
- Match the original's size, colour, outline or glow and position. Same class of label, same style. Fonts only from `fonts/`:
  `ui.ttf`, `ui-bold.ttf`, `ui-black.ttf` (rounded, like the game's), `slab.ttf`, `hand.ttf` (handwriting), `logo.ttf`.
- Full words. Condense before abbreviating (`squeeze` in the style, 0.75 at the narrowest); break in two lines where the
  sprite is tall enough. If it still won't fit, use the shortest full wording and report it.
- On artwork, repaint what was behind the Japanese; no flat patch.

## Check every picture
- `python -X utf8 tools/gfx.py look PIC OUT.png 3 [x,y,w,h]` puts Japanese above English: read it, zoomed. Every letter readable,
  baseline shared, no Japanese left, nothing clipped at a sprite's edge.
- `python -X utf8 tools/gfx.py draw GROUP` ends without an error (it also checks that each set fits its slot in the disc file).

## Report (your final message, short)
Per picture: done, or not done and why; sprites that grew or moved; wording that had to be shortened; new terms
(`JP<TAB>EN`); shared-code changes you need; anything the original has that you left Japanese.
