"""Board HUD (1160_03) and the orange crate (1160_00): lettering on boxes, cards and artwork that gfx.py's rows can't do.

    python -X utf8 tools/gfx_hud.py     # -> gfx/out/1160_03.png, 1160_00.png (gfx/hud.tsv draws 1160_02)
"""
import numpy as np
from scipy.ndimage import find_objects, label

import gfx

# rect, English, style[, align]; on the transparent ground
LABELS = [
    # turn count: "Move" [N] "more"; a second digit reaches into the left of "more"
    ("360,0,36,20", "Move", "hud-squares"), ("396,0,36,20", "more", "hud-squares", "r"),
    # roulette menu, rows of 12 (the game steps down from sprite 8)
    # its System menu is smaller: Back to Title filled the whole button
    *[(f"130,{36 + 12 * i},68,12", t, "hud11" if i < 5 else "hud10") for i, t in enumerate(
        ["Roulette", "Card", "Check Map", "Auto Play", "System", "Options", "Save", "Load", "Back to Title", "Restart",
         "Screenshot"])],
    ("374,58,24,8", "Turn", "hud8"), ("406,82,68,12", "End Turn", "hud11"), ("412,103,22,12", "Map", "hud10"),
    ("226,130,56,12", "Yes", "hud11"), ("282,130,56,12", "No", "hud11"), ("338,130,56,12", "Buy Out", "hud10"),
    ("394,130,56,12", "Battle", "hud10"), ("450,130,56,12", "Do Nothing", "hud10"),
    ("394,142,30,10", "Area", "hud10"), ("424,142,40,10", "Equipment", "hud10"), ("464,142,30,10", "Sale", "hud10"),
    ("494,142,18,10", "GP", "hud10"),
    ("394,152,34,10", "Stage", "hud10", "r"), ("428,152,32,10", "Menu", "hud10"),
    ("294,162,78,10", "Check Map", "hud10"), ("372,162,20,10", "OK", "hud10"),
    ("392,162,70,10", "Stop Roulette", "hud10"), ("462,162,42,10", "To Win", "hud10"),
    ("294,172,46,10", "Turns Left", "hud10"), ("340,172,38,10", "Show Goal", "hud10"), ("378,172,38,10", "Target GP", "hud10"),
    ("416,172,62,10", "Show Minimap", "hud10"),
    # 338..408 and 408..448 on screen; sprites 107/108 cut at 398
    ("338,182,60,10", "Exam Subject", "hud10"), ("398,182,50,10", "Topics", "hud10"),
    ("448,182,36,10", "System", "hud10"), ("484,182,20,10", "Back", "hud10"),
    ("409,226,38,14", "Answered", "hud-score"), ("447,226,38,14", "Correct", "hud-score"),
    ("397,240,40,10", "Money", "hud10"), ("437,240,40,10", "Total GP", "hud10"),
    ("450,212,60,14", "Exam Results", "hud11"), ("468,192,20,20", "pt", "hud-points"),   # the game's own text says "5000pt"
]
# the player cards' baked-in rank counter (digit is drawn before it): no suffix fits all four ranks, so it goes
CARD_RANK = [(53 + 72 * i, 187, 11, 11) for i in range(4)]
RANK_SPRITE = (112, 168, 12, 12)
# text boxes: (area to repaint, column or pixel that holds the background, English, style)
BOXES = [
    ((290, 228, 35, 15), "Subject", "hud10"), ((328, 228, 35, 15), "Question", "hud10"),
]
TAGS = ["Buy", "Battle", None, "Card", "Skip"]   # sprites 162..166; the third is FREE
STAMPS = [
    ((0, 252, 84, 84), "Excellent\\nwork!", "hud-stamp-red"),
    ((86, 252, 78, 80), "Well\\ndone!", "hud-stamp-gold"),
    ((166, 252, 78, 80), "Try a\\nlittle\\nharder!", "hud-stamp-blue"),
]


def put(idx, pal, box, text, style, align="c"):
    x, y, w, h = box
    t = gfx.text_layer((w, h), text, gfx.style(style), align)
    under = gfx.premultiplied(pal)[idx[y:y + h, x:x + w]]
    new = gfx.to_index(t + under * (1 - t[..., 3:]), pal)
    idx[y:y + h, x:x + w] = np.where(t[..., 3] > 0.02, new, idx[y:y + h, x:x + w])


def hud():
    idx, pal = gfx.original("1160_03")[:2]
    src, idx = idx, idx.copy()
    for box, text, style, *align in LABELS:
        x, y, w, h = gfx.rect(box)
        idx[y:y + h, x:x + w] = gfx.blank_index(src, pal, x, y, w, h)
        put(idx, pal, (x, y, w, h), text, style, *align)
    x, y, w, h = RANK_SPRITE
    idx[y:y + h, x:x + w] = gfx.blank_index(src, pal, x, y, w, h)
    for x, y, w, h in CARD_RANK:   # the card's header is horizontal stripes
        idx[y:y + h, x:x + w] = src[y:y + h, x - 1:x]
    for (x, y, w, h), text, style in BOXES:
        idx[y:y + h, x:x + w] = src[y, x]
        put(idx, pal, (x, y, w, h), text, style)
    for i, text in enumerate(TAGS):
        if text:
            x = 320 + 24 * i
            idx[309:319, x + 2:x + 23] = src[309:319, x + 2:x + 3]
            put(idx, pal, (x + 2, 308, 20, 12), text, "hud-tag")   # one pixel of margin on the right
    rgba = pal[src].astype(int)
    white = int(gfx.to_index(np.ones((1, 1, 4)), pal)[0, 0])
    for (x, y, w, h), text, style in STAMPS:
        ink = (rgba[y:y + h, x:x + w, 3] > 0) & (rgba[y:y + h, x:x + w, :3].min(2) < 250)
        parts, _ = label(ink, np.ones((3, 3)))
        for k, (ys, xs) in enumerate(find_objects(parts), 1):   # characters are small islands, the blossom's rim isn't
            if max(ys.stop - ys.start, xs.stop - xs.start) <= 50:
                part = idx[y:y + h, x:x + w]
                part[parts == k] = white
        put(idx, pal, (x + 12, y + 14, w - 24, h - 24), text, style)
        if style == "hud-stamp-red":   # one stroke touches the inner rim, so it isn't an island
            idx[273:286, 27:38] = white
    return idx, pal


def crate():
    idx, pal = gfx.original("1160_00")[:2]
    idx = idx.copy()
    pale = gfx.to_index(np.array([[[222, 240, 244, 255]]]) / 255, pal)[0, 0]
    idx[19:30, 12:60] = pale   # a plain pale band: at this size an outlined word turns to noise
    put(idx, pal, (12, 19, 48, 11), "Hothouse Mikan", "hud-crate")
    return idx, pal


if __name__ == "__main__":
    gfx.OUT.mkdir(parents=True, exist_ok=True)
    for pic, (idx, pal) in {"1160_03": hud(), "1160_00": crate()}.items():
        gfx.save(idx, pal, gfx.OUT / f"{pic}.png")
        gfx.put_set(gfx.entry(1160), pic, idx)   # raises if the set outgrows its slot
        print(pic)
