"""Group art: text on artwork and on opaque grounds (gfx.py's rows would empty to transparent).

    python -X utf8 tools/gfx_art.py [PIC_PREFIX ...]     # -> gfx/out/*.png, from work/pics originals (default: all)
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx

BLACK = (0, 0, 0, 255)


def load(pic):
    idx, pal, _, _ = gfx.original(pic)
    return pal[idx].astype(float)


def save(pic, rgba, changed):
    """Only the changed pixels are re-quantised; the set must still fit its slot."""
    idx, pal, _, _ = gfx.original(pic)
    a = rgba / 255
    pre = np.concatenate([a[..., :3] * a[..., 3:], a[..., 3:]], 2)
    out = np.where(changed, gfx.to_index(pre, pal), idx).astype(np.uint8)
    gfx.save(out, pal, gfx.OUT / f"{pic}.png")
    gfx.put_set(gfx.entry(int(pic.split("_")[0])), pic, out)
    print(pic)


def text(size, s, font, pt, fill, align="l", outline=()):
    st = dict(font=font, size=pt, fill=fill, gap=0, squeeze=0.75, slant=0, outline=list(outline))
    return gfx.text_layer(size, s, st, align)


def put(img, layer, x, y, alpha=1.0):
    """Premultiplied float layer over an opaque-or-not RGBA 0-255 picture, clipped to it."""
    H, W = img.shape[:2]
    h, w = layer.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0:
        return
    t = layer[y0 - y:y1 - y, x0 - x:x1 - x] * alpha
    u = img[y0:y1, x0:x1]
    u[..., :3] = t[..., :3] * 255 + u[..., :3] * (1 - t[..., 3:])
    u[..., 3:] = t[..., 3:] * 255 + u[..., 3:] * (1 - t[..., 3:])


def changed_from(pic, img):
    return (np.abs(img - load(pic)) > 2).any(2)


def pages(pic, lines, font, pt):
    """Black text on a plain ground: clear the 480x272 screen, write the lines (x, centre y, text)."""
    img = load(pic)
    ground = img[2, 2].copy()
    img[:, :480] = ground
    for x, cy, s in lines:
        w = 480 - x - 8 if x else 460
        put(img, text((w, 21), s, font, pt, BLACK, "l" if x else "c"), x or 10, cy - 10)
    save(pic, img, changed_from(pic, img))


def overlays():
    pages("1072_00", [
        (21, 24, "Each person receives some virtual currency"),
        (21, 53, "and uses it to buy and sell, collecting equipment."),
        (21, 105, "However, you can also take equipment by having avatars fight."),
        (21, 156, "Unlike a normal Summoner Test War between classes,"),
        (21, 186, "this time it's every man for himself, in groups of four."),
        (21, 237, "Come first three times in a row and you get a prize."),
    ], "ui-bold.ttf", 14.5)
    pages("1073_00", [
        (21, 20, "As for the prize, students' wishes will be honored"),
        (21, 46, "as far as is feasible."),
    ], "ui-bold.ttf", 14.5)
    pages("1103_00", [
        (67, 128, "This is a work of fiction. It has no connection"),
        (67, 146, "with any real person or organization."),
    ], "ui.ttf", 14)
    pages("1104_00", [
        (0, 90, "<Notice>"),
        (34, 109, "Distributing game software over the Internet without the"),
        (34, 125, "rights holder's permission, or downloading it knowing it was"),
        (34, 141, "distributed illegally, is strictly prohibited by law."),
        (0, 180, "We ask for your understanding and cooperation."),
    ], "ui.ttf", 14)


def blackboard():
    pic = "1074_00"
    img = load(pic)
    rgb = img[..., :3].astype(np.uint8)
    lum = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    low = cv2.morphologyEx(lum, cv2.MORPH_OPEN, np.ones((13, 13), np.uint8))
    mask = np.zeros(lum.shape, np.uint8)
    mask[44:164, 74:408] = 1
    mask &= (lum.astype(int) - low > 14).astype(np.uint8)
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=2)
    img[..., :3] = cv2.inpaint(rgb, mask, 4, cv2.INPAINT_TELEA)
    img[..., :3][mask > 0] += np.random.default_rng(1).normal(0, 2, (int(mask.sum()), 1))   # the board's grain
    chalk = (222, 218, 224, 255)
    for i, s in enumerate(["Battle for equipment using virtual currency.",
                           "Equipment can also be taken in avatar battles.",
                           "No class wars: solo battles in groups of four.",
                           "Held all over the school. Come first 3 times",
                           "in a row and you will be awarded a prize."]):
        y = 49 + i * 22
        put(img, text((332, 21), s, "hand.ttf", 17.5, chalk), 92, y)
        if i < 4:   # the tick, the font has none
            tick = Image.new("L", (48, 48), 0)
            ImageDraw.Draw(tick).line([(5, 24), (16, 40), (42, 8)], fill=255, width=6, joint="curve")
            a = np.asarray(tick.resize((12, 12), Image.LANCZOS), float)[..., None] / 255
            put(img, np.concatenate([a * np.array(chalk[:3]) / 255, a], 2), 78, y + 4)
    save(pic, img, changed_from(pic, img))


def cover():
    pic = "1083_00"
    img = load(pic)
    rgb = img[..., :3].astype(np.uint8)
    lum = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    paper = cv2.morphologyEx(lum, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)))
    zone = np.zeros(lum.shape, np.uint8)
    quads = [[(465, 520), (890, 190), (1000, 260), (590, 610)],
             [(630, 530), (990, 310), (1085, 395), (770, 660), (660, 640)],
             [(925, 515), (1190, 430), (1235, 495), (955, 590)]]
    for q in quads:
        cv2.fillPoly(zone, [np.array([(x // 4 + 90, y // 4 + 60) for x, y in q])], 1)
    mask = zone & (paper.astype(int) - lum > 22).astype(np.uint8)
    mask = cv2.dilate(mask, np.ones((3, 3), np.uint8), iterations=2) & cv2.dilate(zone, np.ones((5, 5), np.uint8))
    img[..., :3] = cv2.inpaint(rgb, mask, 5, cv2.INPAINT_TELEA)

    page = Image.new("RGBA", (180, 60), (0, 0, 0, 0))
    ink, edge = (66, 45, 22, 255), [(1.3, (255, 244, 214, 255))]
    for s, pt, y, h in [("You, Me, and the", 14, 0, 18), ("Storm of First Love!", 17, 18, 22),
                        ("Golden Memories Edition", 11, 42, 16)]:
        t = text((180, h), s, "ui-black.ttf", pt, ink, "c", edge)
        a = t[..., 3:]
        im = Image.fromarray(np.uint8(np.concatenate([t[..., :3] / np.maximum(a, 1e-6), a], 2).clip(0, 1) * 255), "RGBA")
        page.alpha_composite(im, (0, y))
    r = np.asarray(page.rotate(27, Image.BICUBIC, expand=True), float) / 255
    r = np.concatenate([r[..., :3] * r[..., 3:], r[..., 3:]], 2)
    put(img, r, 292 - r.shape[1] // 2, 180 - r.shape[0] // 2)
    save(pic, img, changed_from(pic, img))


def flat_sign():
    pic = "1091_00"
    img = load(pic)
    plate = img[190:201, 380:469]
    plate[1:-1] = np.median(img[[189, 190, 200], 380:469], 0)[None]
    put(img, text((89, 13), "Fumizuki Academy", "ui-bold.ttf", 10, (82, 82, 92, 255), "c"), 380, 189)
    save(pic, img, changed_from(pic, img))


def shear(layer):
    """The isometric slope of the gate walls: each two columns one pixel higher than the two before."""
    h, w = layer.shape[:2]
    out = np.zeros((h + (w - 1) // 2, w, 4))
    for i in range(w):
        top = (w - 1) // 2 - i // 2
        out[top:top + h, i] = layer[:, i]
    return out


def iso_signs():
    ink = (62, 62, 68, 255)
    # 1171: one line on the whole plate
    pic = "1171_04"
    img = load(pic)
    for x in range(400, 488):
        t = 155 - (x - 397) // 2
        a, b = img[t + 3, x].copy(), img[t + 15, x].copy()
        for v in range(4, 15):
            img[t + v, x] = a + (b - a) * (v - 3) / 12
    s = shear(text((86, 14), "Fumizuki Academy", "ui-bold.ttf", 10, ink, "c"))
    put(img, s, 400, 157 - (400 - 397) // 2 - (86 - 1) // 2)
    save(pic, img, changed_from(pic, img))

    # 1165: the map's bottom edge cuts the plate, so the name goes in two lines on a taller plate
    pic = "1165_11"
    img, grow = load(pic), 9
    src = img.copy()
    for x in range(0, 92):
        t = 121 + (91 - x) // 2
        col = [src[y, min(x, 87)] for y in range(t, t + 4) if y < 160]
        if not col:
            continue
        body = src[t + 3, x] if t + 3 < 160 else src[min(t - 1 + 4, 159), x]
        for v in range(-grow, 18):
            y = t + v
            if y >= 160:
                break
            if x >= 89:   # the right-hand rim
                img[y, x] = src[min(max(y, t + 1), t + 15, 159), x]
            elif v < 16:
                k = v + grow
                img[y, x] = src[min(t + k, 159), x] if k < 2 and t + k < 160 else body
    s = shear(text((52, 24), "Fumizuki\\nAcademy", "ui-bold.ttf", 10, ink, "r"))
    put(img, s, 36, 121 + (91 - 87) // 2 - grow + 2)
    save(pic, img, changed_from(pic, img))


# --- 1167: the backdrop logo. 20 tiles, column-major, 4 columns of 5 ---
LW, LH, REF = 406, 335, (1640, 843)
# where the copies of the logo lie (top-left, rough: refined by matching)
COPIES = [(1640, 843), (1214, 1013), (1572, 393), (1127, 547), (700, 715), (775, 1175), (1735, 1300), (615, 220),
          (1050, 62), (102, -45), (180, 385), (-324, 125), (545, -200), (343, 1337), (1998, 223)]
# the building on the 2048x1360 map, shadow not included: nothing inside is touched
BUILDING = [
    [(0, 612), (181, 526), (197, 531), (376, 612), (673, 466), (673, 447), (1215, 180), (1215, 0), (1720, 0), (1973, 87),
     (1973, 298), (2016, 318), (2016, 338), (960, 869), (690, 1000), (668, 976), (668, 972), (890, 1068), (900, 1062),
     (890, 1072), (775, 1135), (920, 1140), (1040, 1200), (1040, 1214), (800, 1330), (778, 1326), (678, 1270),
     (648, 1212), (535, 1268), (346, 1175), (0, 1350)],
]


def tile(c, r):
    return f"1167_{c * 5 + r:02d}"


def backdrop():
    src = np.vstack([np.hstack([load(tile(c, r))[..., :3] for c in range(4)]) for r in range(5)])
    H, W = src.shape[:2]
    R, G, B = src[..., 0], src[..., 1], src[..., 2]
    building = np.zeros((H, W), np.uint8)
    for poly in BUILDING:
        cv2.fillPoly(building, [np.array(poly)], 1)
    bg = (cv2.dilate(building, np.ones((13, 13), np.uint8)) == 0) & (R > 40)

    # what the logo tints: within one row every ground colour (stripe under white rings) lies on a line G = kR + c, B = kR + c
    tintmap = np.zeros((H, W, 2), np.float32)
    for y in range(H):
        xs = np.flatnonzero(bg[y])
        if len(xs) < 20:
            continue
        for i, c in enumerate((G, B)):
            keep = xs
            for _ in range(5):
                k = np.polyfit(R[y, keep], c[y, keep], 1) if np.ptp(R[y, keep]) > 0 else (0, np.median(c[y, keep]))
                res = c[y, xs] - (k[0] * R[y, xs] + k[1])
                keep = xs[np.abs(res - np.median(res)) < 6]
                if len(keep) < 20:
                    keep = xs
            tintmap[y, xs, i] = res - np.median(res)

    # place every copy
    e = np.clip(tintmap[..., 0] + tintmap[..., 1], -30, 30)
    P = 500
    e = np.pad(e, P).astype(np.float32)
    t = e[P + REF[1]:P + REF[1] + LH, P + REF[0]:P + REF[0] + LW]
    copies = []
    for x, y in COPIES:
        win = e[P + y - 40:P + y + 40 + LH, P + x - 40:P + x + 40 + LW]
        _, v, _, (dx, dy) = cv2.minMaxLoc(cv2.matchTemplate(win, t, cv2.TM_CCOEFF_NORMED))
        at = (x - 40 + dx, y - 40 + dy) if v > 0.15 else (x, y)
        visible = bg[max(at[1], 0):max(at[1] + LH, 0), max(at[0], 0):max(at[0] + LW, 0)].sum()
        print("copy", at, round(v, 2), int(visible))
        copies.append(at)

    # its silhouette, from the copy that lies wholly on the backdrop: tint against the blue, filled
    crop = e[P + REF[1]:P + REF[1] + LH, P + REF[0]:P + REF[0] + LW]
    sil = (cv2.GaussianBlur(np.abs(crop), (7, 7), 0) > 2.5).astype(np.uint8)
    sil = cv2.morphologyEx(sil, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
    sil = cv2.morphologyEx(sil, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    pad = 12
    sil = cv2.dilate(np.pad(sil, pad), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
    sh, sw = sil.shape

    def window(a, x, y, fill):
        out = np.full((sh, sw) + a.shape[2:], fill, a.dtype)
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + sw, W), min(y + sh, H)
        if x1 > x0 and y1 > y0:
            out[y0 - y:y1 - y, x0 - x:x1 - x] = a[y0:y1, x0:x1]
        return out

    masked = np.zeros((H, W), bool)
    for x, y in copies:
        x, y = x - pad, y - pad
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + sw, W), min(y + sh, H)
        if x1 > x0 and y1 > y0:
            masked[y0:y1, x0:x1] |= sil[y0 - y:y1 - y, x0 - x:x1 - x] > 0
    tinted = (cv2.GaussianBlur(np.abs(tintmap).sum(2), (5, 5), 0) > 9) & bg
    masked |= cv2.dilate(tinted.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    masked &= bg
    known = bg & ~masked

    # first guess: along each row, straight across the logo; then what the logo adds = the median over its copies
    guess = src.copy()
    for y in range(H):
        xs = np.flatnonzero(known[y])
        if len(xs):
            for c in range(3):
                guess[y, masked[y], c] = np.interp(np.flatnonzero(masked[y]), xs, src[y, xs, c])
    # obs = k*ground + c per logo pixel (k = 1 - its opacity), fitted over all copies, outliers (ring edges) weighed down
    seen = np.where(masked[..., None], src, np.nan)
    obs = np.stack([window(seen, x - pad, y - pad, np.nan) for x, y in copies])
    under = np.stack([window(guess, x - pad, y - pad, np.nan) for x, y in copies])
    ok = np.isfinite(obs)
    obs0, under0 = np.nan_to_num(obs), np.nan_to_num(under)
    w = ok.astype(float)
    for _ in range(6):
        n = np.maximum(w.sum((0, 3)), 1e-6)[..., None]
        mu, mo = (w * under0).sum(0) / np.maximum(w.sum(0), 1e-6), (w * obs0).sum(0) / np.maximum(w.sum(0), 1e-6)
        du = under0 - mu
        k = (w * du * (obs0 - mo)).sum((0, 3)) / np.maximum((w * du * du).sum((0, 3)), 1e-6)
        k = np.where(n[..., 0] > 6, k, 1).clip(0.65, 1)[..., None]
        c = mo - k * mu
        w = ok / np.maximum(np.abs(obs0 - k * under0 - c), 4)

    est = src.copy()
    for x, y in copies:
        x, y = x - pad, y - pad
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + sw, W), min(y + sh, H)
        if x1 > x0 and y1 > y0:
            part, m = est[y0:y1, x0:x1], masked[y0:y1, x0:x1]
            at = np.s_[y0 - y:y1 - y, x0 - x:x1 - x]
            part[m] = (src[y0:y1, x0:x1][m] - c[at][m]) / k[at][m]

    # snap each pixel to one of the ground colours of its own row (stripe x ring), then smooth along the row
    clean = src.copy()
    for y in range(H):
        xs, ms = np.flatnonzero(known[y]), np.flatnonzero(masked[y])
        if not len(ms):
            continue
        rows = [y]
        if len(xs) < 40:   # borrow from rows of the same stripe
            rows += [v for v in range(max(y - 60, 0), min(y + 60, H)) if known[v].sum() > 200
                     and np.abs(np.median(src[v][known[v]], 0) - np.median(est[y][ms], 0)).sum() < 14]
        cols = np.concatenate([src[v][known[v]] for v in rows])
        if not len(cols):
            continue
        u, count = np.unique(cols.astype(int), axis=0, return_counts=True)
        cand = u[count >= max(3, len(cols) // 200)]
        if not len(cand):
            cand = u
        k = 31
        line = np.pad(est[y], ((k // 2, k // 2), (0, 0)), mode="edge")
        ok = np.pad(known[y] | masked[y], k // 2)
        line[~ok] = np.nan
        med = np.nanmedian(np.lib.stride_tricks.sliding_window_view(line, k, 0)[ms], 2)
        clean[y, ms] = cand[((med[:, None] - cand[None]) ** 2).sum(2).argmin(1)]

    # ring edges come out ragged: take the median with the rows one and two stripe periods (21.6 px) away
    steps = [-43, -22, 0, 22, 43]
    lum = clean[..., 0] + clean[..., 1] * 1e-3   # red tells the ground colours apart
    lum = np.where(bg, lum, np.nan)
    stack = np.stack([np.roll(lum, s, 0) for s in steps])
    pick = np.argsort(stack, 0)   # NaNs last
    n = np.isfinite(stack).sum(0)
    mid = np.take_along_axis(pick, np.maximum(n - 1, 0)[None] // 2, 0)[0]
    colours = np.stack([np.roll(clean, s, 0) for s in steps])
    smooth = np.take_along_axis(colours, mid[None, ..., None], 0)[0]
    fix = masked & (n >= 3) & (np.abs(smooth - clean).sum(2) < 60)
    clean[fix] = smooth[fix]

    # the English logo, built like the title's, at the same faint strength and the same tilt
    big = np.zeros((190, 440, 4))
    for s, y, h, pt, fill, glow in [
            ("BAKA AND TEST", 0, 85, 66, [(236, 196, 48, 255), (232, 150, 56, 255), (214, 92, 88, 255)], (190, 90, 200, 255)),
            ("Summon the Beasts", 84, 78, 49, [(240, 62, 92, 255), (238, 40, 140, 255)], (90, 170, 190, 255))]:
        layer = text((440, h), s, "logo.ttf", pt, fill, "c",
                     [(1.8, (110, 30, 100, 255)), (6, (255, 255, 255, 255)), (8.5, glow)])
        over = layer[..., 3:]
        big[y:y + h] = layer + big[y:y + h] * (1 - over)
    im = Image.fromarray(np.uint8(big.clip(0, 1) * 255), "RGBa").rotate(-29, Image.BICUBIC, expand=True)
    logo = np.asarray(im, float) / 255
    ys, xs = np.nonzero(sil)
    cx, cy = (xs.min() + xs.max()) // 2 - pad, (ys.min() + ys.max()) // 2 - pad
    new = np.dstack([clean, np.full((H, W), 255.0)])
    layer = np.zeros((H, W, 4))
    lh, lw = logo.shape[:2]
    for x, y in copies:
        x, y = x + cx - lw // 2, y + cy - lh // 2
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + lw, W), min(y + lh, H)
        if x1 > x0 and y1 > y0:
            layer[y0:y1, x0:x1] = logo[y0 - y:y1 - y, x0 - x:x1 - x]
    layer *= bg[..., None]
    put(new, layer, 0, 0, alpha=0.17)
    changed = masked | (layer[..., 3] > 0.05)
    Image.fromarray(np.uint8(new[..., :3].clip(0, 255))).save(gfx.ROOT / "work/gfx/art/1167_map.png")
    Image.fromarray(np.uint8(clean.clip(0, 255))).save(gfx.ROOT / "work/gfx/art/1167_clean.png")
    for c in range(4):
        for r in range(5):
            at = np.s_[r * 272:(r + 1) * 272, c * 512:(c + 1) * 512]
            if changed[at].sum() > 20:
                save(tile(c, r), new[at].copy(), changed[at])


if __name__ == "__main__":
    gfx.OUT.mkdir(parents=True, exist_ok=True)
    (gfx.ROOT / "work/gfx/art").mkdir(parents=True, exist_ok=True)
    jobs = {"1072": overlays, "1074": blackboard, "1083": cover, "1091": flat_sign, "1165": iso_signs, "1167": backdrop}
    for k, f in jobs.items():
        if not sys.argv[1:] or k in sys.argv[1:]:
            f()
