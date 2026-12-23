# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `fonts/en18.png` | M PLUS Rounded 1c Medium 1.060, https://github.com/google/fonts/tree/main/ofl/mplusrounded1c | OFL 1.1 (`fonts/OFL.txt`; also in the TTF's name table) | yes | 18 px text: story, log, names, extras, prompts (`lt.bin`) | rendered at 15.5 pt to 4 greys by `tools/enfont.py make`, side bearings cut to 1 px |
| `fonts/en14.png` | M PLUS Rounded 1c Bold 1.060, same place | OFL 1.1 | yes | 14 px text: board windows, chatter, free play (`pr.bin`) | the same at 12 pt |
| `fonts/ui.ttf`, `ui-bold.ttf`, `ui-black.ttf` | M PLUS Rounded 1c Medium, Bold and Black 1.060, same place | OFL 1.1 (`fonts/OFL.txt`) | yes | text drawn into pictures, system messages, staff roll | cut down to Latin letters |
| `fonts/slab.ttf` | Alfa Slab One, https://github.com/google/fonts/tree/main/ofl/alfaslabone | OFL 1.1 (`fonts/OFL-alfaslabone.txt`) | yes | text drawn into pictures | none |
| `fonts/logo.ttf` | Lilita One, https://github.com/google/fonts/tree/main/ofl/lilitaone | OFL 1.1 (`fonts/OFL-lilitaone.txt`) | yes | text drawn into pictures | none |
| `fonts/hand.ttf` | Patrick Hand, https://github.com/google/fonts/tree/main/ofl/patrickhand | OFL 1.1 (`fonts/OFL-patrickhand.txt`) | yes | text drawn into pictures | none |
| `fonts/serif.ttf` | PT Serif Bold 1.000W, https://github.com/google/fonts/tree/main/ofl/ptserif | OFL 1.1 (`fonts/OFL-ptserif.txt`) | yes | the rules scroll (`MOV_PR.pmf`) | cut down to Latin letters; renamed "Rules Serif", because the licence reserves the name "PT Serif" |

The TTFs of the two sheets are not in git: put `MPLUSRounded1c-Medium.ttf` and `-Bold.ttf` in `work/fonts/` to render the sheets again. The
build needs only the sheets.
