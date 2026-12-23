"""Banners group: pictures gfx.py rows can't draw (glyph-cell banners, text on card artwork).

    python -X utf8 tools/gfx_banners.py     # -> gfx/out/{1160_05,1160_07,1163_*,1172_01}.png, from the originals

Board banners that drop in letter by letter are N texture cells the code draws at a fixed screen pitch (hardcoded in
the EBOOT). The English is painted as one screen-space strip and cut into those cells; each cell holds one chunk."""
import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx

SS = gfx.SS
W, K = (255, 255, 255, 255), (35, 35, 40, 255)
SILVER = [W, W, (200, 200, 205, 255)]
EDGED = [(2, K), (4, W), (5, (80, 80, 95, 255))]


def chunk_mask(text, font, size, width, height, squeeze=(0.6, 1.15), align="c"):
    """L mask (supersampled) of one line, scaled towards `width`, capitals centred in `height`."""
    f = gfx.font(font, round(size * SS))
    cap = f.getbbox("H")
    natural = f.getlength(text)
    k = min(width * SS / natural, squeeze[1])
    assert k >= squeeze[0], f"{text!r}: needs squeeze {k:.2f}"
    m = Image.new("L", (int(natural) + 8 * SS, height * SS), 0)
    y = (height * SS - (cap[3] - cap[1])) / 2 - cap[1]
    ImageDraw.Draw(m).text((4 * SS, y), text, font=f, fill=255)
    m = m.resize((round(m.width * k), m.height), Image.LANCZOS)
    left = {"l": 0, "c": (width * SS - natural * k) / 2, "r": width * SS - natural * k}[align]
    return m, round(left - 4 * SS * k)


def style(mask, w, h, fill, outline, slant=0):
    """Premultiplied RGBA of a supersampled mask with the style's outlines and vertical gradient."""
    if slant:
        mask = mask.transform(mask.size, Image.AFFINE, (1, slant, -slant * h * SS / 2, 0, 1, 0), Image.BICUBIC)
    a = np.asarray(mask, float) / 255

    def small(x):
        return x.reshape(h, SS, w, SS).mean((1, 3))

    res = np.zeros((h, w, 4))
    for width, colour in sorted(outline, key=lambda o: -o[0]):
        res = gfx.over(res, small(gfx.grow(a, width * SS)), colour)
    if isinstance(fill, list):
        ys = np.flatnonzero(small(a).max(1) > 0.5)
        k = np.clip((np.arange(h) - ys[0]) / max(ys[-1] - ys[0], 1), 0, 1)
        stops = np.linspace(0, 1, len(fill))
        fill = np.stack([np.interp(k, stops, [c[i] for c in fill]) for i in range(4)], 1)[:, None, :]
    return gfx.over(res, small(a), fill)


def put(idx, pal, layer, x, y):
    h, w = layer.shape[:2]
    under = gfx.premultiplied(pal)[idx[y:y + h, x:x + w]]
    new = gfx.to_index(layer + under * (1 - layer[..., 3:]), pal)
    idx[y:y + h, x:x + w] = np.where(layer[..., 3] > 0.02, new, idx[y:y + h, x:x + w])


def banner(idx, pal, at, cell, tex_pitch, screen_pitch, chunks, font, size, pad, **st):
    """`at` = first cell's u,v; `cell` = its w,h. chunks: one str or (str, align) per cell."""
    (u, v), (cw, h), n = at, cell, len(chunks)
    wide = screen_pitch * (n - 1) + cw
    # each cell owns a disjoint slice of the screen strip, so overlapping cells never draw a pixel twice
    lap = max(cw - screen_pitch, 0) // 2
    cuts = [0] + [screen_pitch * i + lap for i in range(1, n)] + [wide]
    mask = Image.new("L", (wide * SS, h * SS), 0)
    for i, c in enumerate(chunks):
        text, align = (c, "c") if isinstance(c, str) else c
        lo, hi = cuts[i] + (pad if i == 0 else 0), cuts[i + 1] - (pad if i == n - 1 else 0)
        if n > 1 and screen_pitch > cw:
            hi = min(hi, screen_pitch * i + cw)   # nothing shows in the gap between cells
        m, left = chunk_mask(text, font, size, hi - lo, h, align=align)
        layer = Image.new("L", mask.size, 0)
        layer.paste(m, (lo * SS + left, 0))
        mask = Image.fromarray(np.maximum(np.asarray(mask), np.asarray(layer)))
    strip = style(mask, wide, h, **st)
    for i in range(n):   # empty every cell first: their texture gaps are never shown
        idx[v:v + h, u + tex_pitch * i:u + tex_pitch * i + cw] = CLEAR
    for i in range(n):
        x0 = screen_pitch * i
        piece = np.zeros((h, cw, 4))
        a, b = cuts[i], min(cuts[i + 1], x0 + cw)
        piece[:, a - x0:b - x0] = strip[:, a:b]
        put(idx, pal, piece, u + tex_pitch * i, v)


def board():
    global CLEAR
    idx, pal = gfx.original("1160_05")[0].copy(), gfx.original("1160_05")[1]
    CLEAR = gfx.blank_index(idx, pal, 0, 0, 1, 1)
    silver = dict(fill=SILVER, outline=EDGED)
    small = dict(fill=SILVER, outline=[(1.3, (45, 45, 60, 255))])

    def whole(at, cell, text, size, font="ui-black.ttf", pad=6, **st):
        banner(idx, pal, at, cell, 0, cell[0], [text], font, size, pad, **st)

    # そこまで！ (at the turn limit and when somebody reaches the target GP)
    whole((184, 58), (232, 56), "Match Over!", 40, **silver)
    # 一回休み
    banner(idx, pal, (184, 116), (48, 48), 50, 50, [("Ski", "r"), ("p  a ", "l"), (" Tu", "r"), ("rn", "l")], "ui-black.ttf", 25, 5,
           fill=[(225, 232, 255, 255), (195, 208, 250, 255), (145, 162, 215, 255)], outline=EDGED)
    # 周達成！ (follows the lap digits; the gap after a narrow 1 is wide, so no hyphen)
    banner(idx, pal, (54, 166), (54, 54), 56, 54, [("La", "r"), "p C", "lea", ("r!", "l")], "ui-black.ttf", 36, 4,
           fill=[W, W, (255, 225, 240, 255), (255, 160, 212, 255)], outline=[(2.5, (208, 48, 110, 255)), (4, W)])
    # チェックポイント通過！ / エリアを独占しました / エリア独占が崩れました
    whole((208, 254), (204, 24), "Checkpoint Passed!", 17, "ui-bold.ttf", 3, **small)
    whole((0, 280), (196, 24), "Area Monopolized!", 17, "ui-bold.ttf", 3, **small)
    whole((196, 280), (216, 24), "Area Monopoly Broken!", 17, "ui-bold.ttf", 3, **small)
    # 試召戦争開始: six cells; its draw code was not found, screen pitch taken as the texture's
    banner(idx, pal, (0, 306), (38, 38), 38, 38, ["Sum", "moner", " Test", " War ", "Begi", ("ns!", "l")], "ui-black.ttf", 19, 3,
           fill=SILVER, outline=[(2.5, (10, 25, 65, 255))])
    # カードGET!!
    banner(idx, pal, (228, 306), (38, 38), 40, 28, ["C", "A", "R", ("D", "l"), ("G", "r"), "E", "T!"], "ui-black.ttf", 27, 3,
           fill=[W, (225, 225, 232, 255), (140, 100, 190, 255), (100, 60, 145, 255)],
           outline=[(1.5, (45, 20, 50, 255)), (3, (250, 240, 140, 255))], slant=0.2)
    # 即時発動カード
    whole((348, 346), (156, 28), "Instant-Effect Card", 16, pad=3, fill=(255, 250, 130, 255), outline=[(2, (50, 35, 10, 255))])
    # 回復試験
    banner(idx, pal, (0, 404), (52, 52), 52, 46, [("Rec", "r"), "over", "y Ex", ("am", "l")], "ui-black.ttf", 30, 6,
           fill=SILVER, outline=[(2, (35, 30, 65, 255)), (4, (65, 165, 255, 255))])
    return {"1160_05": idx}


def subjects():
    """1160_07: 64x32 cells, school over subject, row-major. On the checkpoint tiles they show at 1:1."""
    idx, pal = gfx.original("1160_07")[0].copy(), gfx.original("1160_07")[1]
    high = ["Japanese", "English", "Math", "Classics", "Biology", "Physics", "Chemistry", "Modern Society", "World History",
            "Japanese\nHistory", "Geography", "Politics &\nEconomics", "Health & P.E."]
    cells = [("High School", s) for s in high]
    cells += [("Middle School", s) for s in ["Japanese", "English", "Math", "Science", "Social Studies", "Health & P.E."]]
    cells += [("Elementary\nSchool", s) for s in ["Japanese", "Arithmetic", "Science", "Social Studies"]]
    for n, (school, subject) in enumerate(cells):
        x, y = n % 4 * 64, n // 4 * 32
        lines = [(s, 9) for s in school.split("\n")] + [(s, 11 if "\n" not in school + subject else 10) for s in subject.split("\n")]
        heights = [11, 14] if len(lines) == 2 else [10, 10, 10]
        mask = Image.new("L", (64 * SS, 32 * SS), 0)
        top = (32 - sum(heights)) // 2
        for (text, size), h in zip(lines, heights):
            size = min(size, size * 61 / (0.77 * gfx.font("ui-bold.ttf", round(size * SS)).getlength(text) / SS))
            m, left = chunk_mask(text, "ui-bold.ttf", size, 61, h + 2, (0.75, 1))
            layer = Image.new("L", mask.size, 0)
            layer.paste(m, (SS + SS // 2 + left, (top - 1) * SS))
            mask = Image.fromarray(np.maximum(np.asarray(mask), np.asarray(layer)))
            top += h
        idx[y:y + 32, x:x + 64] = 0
        put(idx, pal, style(mask, 64, 32, W, [(1.2, (78, 78, 78, 255))]), x, y)
    return {"1160_07": idx}


def text_on(idx, pal, lines, font, size, fill, outline, width, keep=None):
    """Lines of (text, centre x, centre y) on a 128x128 card; `keep` = pixels that stay in front."""
    mask = Image.new("L", (128 * SS, 128 * SS), 0)
    for text, cx, cy in lines:
        m, left = chunk_mask(text, font, size, width, 40, (0.6, 1))
        layer = Image.new("L", mask.size, 0)
        layer.paste(m, (round((cx - width / 2) * SS) + left, (cy - 20) * SS))
        mask = Image.fromarray(np.maximum(np.asarray(mask), np.asarray(layer)))
    layer = style(mask, 128, 128, fill, outline)
    if keep is not None:
        layer[keep] = 0
    put(idx, pal, layer, 0, 0)


def erase(idx, pal, mask):
    """Repaint the masked pixels from their surroundings."""
    rgb = np.ascontiguousarray(pal[idx][..., :3])
    new = cv2.inpaint(rgb, mask.astype(np.uint8), 3, cv2.INPAINT_TELEA)
    full = np.concatenate([new / 255, np.ones((*idx.shape, 1))], 2)
    idx[mask] = gfx.to_index(full, pal)[mask]


def retile(idx, pal, area, sample, period, tone_x):
    """Repaint `area` of a card with its dotted ground: the median period x period dot tile of the clean pixels in
    `sample` (a mask), over the row tone read at column tone_x, with the thin inner frame lines put back."""
    x0, y0, x1, y1 = area
    rgb = pal[idx][..., :3].astype(float)
    rows = np.r_[14:y0, y1:88]   # beside the text the column is clean
    fit = np.polyfit(rows, rgb[rows, tone_x], 2)
    ground = rgb - np.stack([np.polyval(fit[:, c], np.arange(128)) for c in range(3)], 1)[:, None]
    tile = np.zeros((period, period, 3))
    for j in range(period):
        for i in range(period):
            phase = sample[j::period, i::period]
            tile[j, i] = np.median(ground[j::period, i::period][phase], 0)
    ys, xs = np.mgrid[y0:y1, x0:x1]
    new = rgb[y0:y1, x0:x1] - ground[y0:y1, x0:x1] + tile[ys % period, xs % period]
    for x in range(x0, x1):   # the frame's inner lines and margin, as they look in a clean row
        if x <= 12 or x >= 87:
            new[:, x - x0] += ground[y1 + 2, x] - tile[(y1 + 2) % period, x % period]
    full = np.concatenate([np.clip(new / 255, 0, 1), np.ones((*ys.shape, 1))], 2)
    idx[y0:y1, x0:x1] = gfx.to_index(full, pal)


def box(x0, y0, x1, y1):
    m = np.zeros((128, 128), bool)
    m[y0:y1, x0:x1] = True
    return m


def cards():
    out = {}
    navy = (58, 62, 82, 255)
    # 買収 under a prohibition sign: both cards share the ground, so set 8 is repainted and copied to set 15
    idx, pal = gfx.original("1163_08")[0].copy(), gfx.original("1163_08")[1]
    c = pal[idx].astype(int)
    red, front = c[..., 0] - c[..., 1] > 30, idx.copy()
    clean = box(48, 14, 86, 32) | box(14, 24, 48, 32) | box(14, 80, 34, 88)
    clean &= ~cv2.dilate(red.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
    retile(idx, pal, (9, 32, 90, 78), clean, 14, 15)
    idx[red] = front[red]   # the sign stays in front
    text_on(idx, pal, [("BUYOUT", 49, 55)], "ui-black.ttf", 27, navy, [(1.2, (190, 190, 195, 255))], 84, red)
    out["1163_08"] = idx
    other, pal15 = gfx.original("1163_15")[0].copy(), gfx.original("1163_15")[1]
    other[32:78, 9:90] = gfx.to_index(gfx.premultiplied(pal)[idx[32:78, 9:90]], pal15)
    out["1163_15"] = other

    idx, pal = gfx.original("1163_23")[0].copy(), gfx.original("1163_23")[1]   # 買収額
    retile(idx, pal, (12, 19, 85, 46), box(14, 50, 32, 90), 10, 15)
    text_on(idx, pal, [("BUYOUT", 48, 26), ("COST", 48, 40)], "ui-black.ttf", 16, navy, [(1.5, (255, 225, 230, 255))], 70)
    out["1163_23"] = idx

    idx, pal = gfx.original("1163_24")[0].copy(), gfx.original("1163_24")[1]   # 所持金
    c = pal[idx].astype(int)
    white = (c[..., 2] > 170) & box(22, 22, 72, 40)
    ink = cv2.dilate(white.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & box(21, 21, 73, 41)
    erase(idx, pal, ink)
    text_on(idx, pal, [("MONEY", 47, 31)], "ui-black.ttf", 15, W, [(1.5, (125, 100, 35, 255))], 44)
    out["1163_24"] = idx

    idx, pal = gfx.original("1163_27")[0].copy(), gfx.original("1163_27")[1]   # 同点化
    retile(idx, pal, (9, 29, 91, 59), box(14, 62, 26, 92), 10, 83)
    text_on(idx, pal, [("TIED", 49, 44)], "ui-black.ttf", 31, W, [(1.8, (110, 70, 75, 255))], 66)
    out["1163_27"] = idx
    return out


def retry():
    idx, pal = gfx.original("1172_01")[0].copy(), gfx.original("1172_01")[1]
    idx[0:20, 0:168] = gfx.blank_index(idx, pal, 0, 0, 1, 1)
    used = np.unique(gfx.original("1172_01")[0][0:20, 0:168])   # the Japanese line's own colours: no red from the NO
    layer = gfx.text_layer((168, 20), "Retry?", {"font": "ui-bold.ttf", "size": 15, "fill": W, "gap": 0, "squeeze": 0.75,
                                                 "slant": 0, "outline": [(1.5, (20, 20, 20, 230))]}, "c")
    idx[0:20, 0:168] = used[gfx.to_index(layer, pal[used])]
    return {"1172_01": idx}


if __name__ == "__main__":
    for pic, idx in (board() | subjects() | cards() | retry()).items():
        gfx.save(idx, gfx.original(pic)[1], gfx.OUT / f"{pic}.png")
        gfx.put_set(gfx.entry(int(pic.split("_")[0])), pic, idx)   # raises if the set outgrows its slot
        print(pic)
