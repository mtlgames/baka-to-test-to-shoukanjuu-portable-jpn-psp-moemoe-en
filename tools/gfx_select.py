"""1157_04 (character select): big names over romaji, and the plate 得意科目 -> gfx/out/1157_04.png.

    python -X utf8 tools/gfx_select.py
"""
import numpy as np

import gfx

PIC = "1157_04"
NAMES = ["Akihisa\\nYoshii", "Mizuki\\nHimeji", "Minami\\nShimada", "Yuji\\nSakamoto", "Hideyoshi\\nKinoshita",
         "Kota\\nTsuchiya", "Shoko\\nKirishima", "Yuko\\nKinoshita", "Miharu\\nShimizu"]
PLATE = 43   # the plate's blue in the game's palette


def letter(idx, pal, x, y, w, h, text, style):
    t = gfx.text_layer((w, h), text, gfx.style(style), "c")
    under = gfx.premultiplied(pal)[idx[y:y + h, x:x + w]]
    new = gfx.to_index(t + under * (1 - t[..., 3:]), pal)
    idx[y:y + h, x:x + w] = np.where(t[..., 3] > 0.02, new, idx[y:y + h, x:x + w])


idx, pal = gfx.original(PIC)[:2]
src, idx = idx, idx.copy()
for i, name in enumerate(NAMES):
    x, y = 48 + 92 * (i % 2), 264 + 36 * (i // 2)
    idx[y:y + 36, x:x + 92] = gfx.blank_index(src, pal, x, y, 92, 36)
    letter(idx, pal, x, y, 92, 36, name, "sel-serif")
idx[424:436, 198:244] = PLATE   # inside the plate's border
letter(idx, pal, 197, 423, 48, 14, "Best Subject", "sel-plate")
gfx.OUT.mkdir(parents=True, exist_ok=True)
gfx.save(idx, pal, gfx.OUT / f"{PIC}.png")
gfx.put_set(gfx.entry(1157), PIC, idx)   # fails if the set no longer fits its slot
print(PIC)
