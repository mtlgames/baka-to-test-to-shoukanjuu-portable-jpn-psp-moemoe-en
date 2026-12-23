"""The opening movie in English (docs/re/graphics.md M1): giant logo letters, the bouncing logo, 11 name cards, the closing logo.

redraw(frames) -> (new frames, changed frame numbers); called by tools/gfx_movies.py. Everything is measured on the frames of the
original: SIFT finds where a card is, and the English is drawn once per card in the coordinates of one reference frame."""
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np
from PIL import Image, ImageDraw

import gfx
import gfx_xmb

W, H, SS = 480, 272, 4


def paste(rgb, layer):
    """rgb (float) with a premultiplied RGBA layer (0-1) over it."""
    rgb[:] = layer[..., :3] * 255 + rgb * (1 - layer[..., 3:])


def warp(canvas, m, grain, bulge=()):
    """An RGBA canvas (grain x the frame's resolution) under the 3x3 map m, both in frame coordinates, at 2x2 samples a pixel."""
    ys, xs = np.mgrid[0:H * 2, 0:W * 2].astype(np.float32) / 2 + 0.25
    for cx, cy, r, s in bulge:
        dx, dy = xs - cx, ys - cy
        k = 1 - s * np.exp(-(dx * dx + dy * dy) / (2 * r * r))
        xs, ys = cx + dx * k, cy + dy * k
    i = np.linalg.inv(m)
    d = i[2, 0] * xs + i[2, 1] * ys + i[2, 2]
    u, v = (i[0, 0] * xs + i[0, 1] * ys + i[0, 2]) / d, (i[1, 0] * xs + i[1, 1] * ys + i[1, 2]) / d
    scale = np.hypot(i[0, 0], i[1, 0]) * grain / 2, np.hypot(i[0, 1], i[1, 1]) * grain / 2
    if max(scale) > 1.2:   # shrinking: blur first, or thin strokes flicker
        canvas = cv2.GaussianBlur(canvas, (0, 0), sigmaX=max(0.45 * scale[0], 0.01), sigmaY=max(0.45 * scale[1], 0.01))
    out = cv2.remap(canvas.astype(np.float32), (u * grain - 0.5).astype(np.float32), (v * grain - 0.5).astype(np.float32), cv2.INTER_LINEAR)
    return out.reshape(H, 2, W, 2, -1).mean((1, 3))


# --- the letters that fill the screen: parts of the logo's バカ, テス and 喚獣, in a new colour every few frames ---
GIANTS = ((1, 48, "BAKA"), (83, 133, "TEST"), (173, 218, "BEASTS"))


def letters(text):
    """(fill, fill + dark edge) coverage of a word filling the screen, slanted like the logo."""
    f = gfx.font("logo.ttf", 1000)
    x0, y0, x1, y1 = f.getbbox(text)
    m = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(m).text((-x0, -y0), text, font=f, fill=255)
    slant, h, w = 0.16, 222, 434
    m = m.resize((w * SS, h * SS), Image.LANCZOS)
    page = Image.new("L", (W * SS, H * SS), 0)
    page.paste(m, (4 * SS, 22 * SS))
    page = page.transform(page.size, Image.AFFINE, (1, slant, -slant * (22 + h) * SS, 0, 1, 0), Image.BICUBIC)
    a = np.asarray(page, float) / 255
    edge = gfx.grow(a, 3 * SS)
    for k in range(1, 7):   # the edge is a solid block running down and to the right
        edge = np.maximum(edge, np.roll(edge if k == 1 else first, (k * SS, k * SS // 2), (0, 1)))
        if k == 1:
            first = gfx.grow(a, 3 * SS)

    def small(x):
        return x.reshape(H, SS, W, SS).mean((1, 3))
    return small(a), small(edge)


def apart(f, a, b):
    """How far each pixel's colour is from the nearest mixture of a and b."""
    d = b - a
    k = (((f - a) * d).sum(2) / np.maximum((d * d).sum(2), 1)).clip(0, 1)
    return np.abs(f - a - k[..., None] * d).max(2)


# per card (by its first frame): first, end, and a frame between them with (next to) nothing in front of the letters
CLEAN = {1: ((5, 48, 16),), 83: ((83, 133, 84),), 173: ((173, 186, 184), (186, 218, 217))}


def moved(clean, frame):
    """The matrix that lays `clean` over `frame`: the letters shake and pulse."""
    pad, best = 12, (-1,)
    edges = [cv2.GaussianBlur(cv2.Canny(x, 60, 160).astype(np.float32), (5, 5), 0) for x in (clean, frame)]
    for zoom in np.arange(0.9, 1.12, 0.005):
        grow = np.float32([[zoom, 0, (1 - zoom) * W / 2], [0, zoom, (1 - zoom) * H / 2]])
        part = cv2.warpAffine(edges[0], grow, (W, H))[pad:H - pad, pad:W - pad]
        _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(edges[1], part, cv2.TM_CCORR_NORMED))
        if score > best[0]:
            best = score, grow + np.float32([[0, 0, x - pad], [0, 0, y - pad]])
    return best[1]


def in_front(shot, clean):
    """Per frame of a card, the mask of what covers the old letters: where it is not `clean` in the frame's place and colours."""
    moves = [moved(clean, f) for f in shot]
    back = np.stack([cv2.warpAffine(f, m, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
                     for f, m in zip(shot, moves)]).astype(np.float32)
    # the letters change colour every few frames; most pixels show them, so a change moves the median
    jump = [np.median(np.abs(a - b).max(2)) > 12 for a, b in zip(back, back[1:])]
    runs = np.split(np.arange(len(shot)), np.flatnonzero(jump) + 1)
    # pixels of one colour in a band of rows of the clean frame share one colour in every other frame too
    key = (clean.astype(int) // 24 * (1, 11, 121)).sum(2) + np.arange(H)[:, None] // 8 * 1331
    order = np.argsort(key, axis=None)
    parts = np.split(order, np.flatnonzero(np.diff(key.ravel()[order])) + 1)
    masks = []
    for run in runs:
        seen, want = back[run].reshape(len(run), -1, 3), np.zeros((H, W, 3), np.float32)
        free = np.ones(seen.shape[:2], bool)
        for _ in range(3):   # again without the pixels found covered, and a little around them
            for part in parts:
                some = seen[:, part][free[:, part]]
                want.reshape(-1, 3)[part] = np.median(some if len(some) > 5 else seen[:, part].reshape(-1, 3), 0)
            free = np.stack([cv2.dilate((np.abs(f - want).max(2) > 40).astype(np.uint8), np.ones((5, 5))).ravel() == 0 for f in back[run]])
        for t in run:
            plate, f = cv2.warpAffine(want, moves[t], (W, H), borderMode=cv2.BORDER_REPLICATE), shot[t].astype(np.float32)
            # an outline may sit two pixels off: compare with the range of the 5x5 pixels around
            low, high = cv2.erode(plate, np.ones((5, 5))), cv2.dilate(plate, np.ones((5, 5)))
            off = (np.maximum(low - f, f - high).max(2) > 26).astype(np.uint8)
            off = cv2.morphologyEx(off, cv2.MORPH_OPEN, np.ones((2, 2)))
            # the characters: large, no thin seams; parts coloured like the letters are inside their outline
            body = cv2.morphologyEx(cv2.morphologyEx(off, cv2.MORPH_CLOSE, np.ones((5, 5))), cv2.MORPH_OPEN, np.ones((9, 9)))
            body = cv2.morphologyEx(body, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
            outline, _ = cv2.findContours(body, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(body, [o for o in outline if cv2.contourArea(o) > 260], -1, 1, -1)
            n, lab, st, _ = cv2.connectedComponentsWithStats(off & (1 - body), connectivity=8)
            bits = np.isin(lab, [i for i in range(1, n) if st[i, 4] >= 5 and max(st[i, 2:4]) < 17 and min(st[i, 2:4]) > 2])
            mask = body | bits.astype(np.uint8)
            # beyond the clean frame's edge nothing tells the old letters: a piece mostly there is one of them
            known = cv2.erode(cv2.warpAffine(np.ones((H, W), np.uint8), moves[t], (W, H)), np.ones((7, 7)), borderValue=1)
            n, lab, st, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
            inside = np.bincount(lab.ravel(), known.ravel(), n)
            masks.append(mask * (inside[lab] > st[lab, 4] / 2).astype(np.uint8))
    return masks


def giants(old, new):
    ys, xs = np.mgrid[0:H, 0:W]
    row = np.floor(ys / 7.5).astype(int)
    dots = np.hypot((xs + row % 2 * 7.5) % 15 - 7.5, ys % 7.5 - 3.75) < 3.6
    dots = cv2.GaussianBlur(dots.astype(np.float32), (3, 3), 0) * 0.13
    for lo, hi, text in GIANTS:
        shot = old[lo:hi].astype(np.int16)
        still = shot[4:] if lo == 1 else shot   # the first frames open from black
        white = np.median(still.min(3), 0) > 215
        dark = np.median(still.max(3), 0) < 165
        fill = cv2.erode((~white & ~dark).astype(np.uint8), np.ones((5, 5))).astype(bool)
        body, edge = letters(text)
        covers = {a + i: m for a, b, c in CLEAN[lo] for i, m in enumerate(in_front(old[a:b], old[c]))}
        looks = []
        for t in range(lo, hi):
            f = old[max(t, 5) if lo == 1 else t].astype(float)
            rows = [y for y in range(H) if fill[y].sum() > 25]
            mid = np.array([np.median(f[y, fill[y]], 0) for y in rows])
            keep = np.ones(len(rows), bool)
            for _ in range(4):
                k = [np.polyfit(np.array(rows)[keep], mid[keep, c], 3) for c in range(3)]
                fit = np.stack([np.polyval(p, rows) for p in k], 1)
                keep = np.abs(mid - fit).max(1) < 14
                if keep.sum() < 40:
                    keep[:] = True
            grad = np.clip(np.stack([np.polyval(p, np.arange(H)) for p in k], 1), 0, 255)[:, None]
            light = f.sum(2)
            rim = np.median(f[light <= np.percentile(light, 4)], 0)   # by colour, not by place: the letters shake
            own = np.stack([np.interp(np.arange(H), rows, cv2.medianBlur(mid[:, c].astype(np.uint8)[:, None], 15)[:, 0]) for c in range(3)], 1)[:, None]
            # what is in front of the letters: whatever is no mixture of two of their three colours
            f, paper = old[t].astype(float), np.full((H, 1, 3), 255.0)
            off = np.min([apart(f, a, b) for a, b in ((paper, grad), (paper, own), (paper, rim + 0 * own), (own, rim + 0 * own))], 0)
            looks.append((grad, rim, cv2.morphologyEx((off > 34).astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2)))))
        # what shows most of the time belongs to the old lettering: coloured wedges between the strokes
        always = cv2.dilate((np.mean([x[2] for x in looks], 0) > 0.45).astype(np.uint8), np.ones((7, 7)))
        for t, (grad, rim, front) in zip(range(lo, hi), looks):
            f = old[t].astype(float)
            # the characters have muted colours; their whole outline stays, with the parts coloured like the letters
            muted = front & (f.max(2) - f.min(2) < 125) & ~cv2.dilate(always, np.ones((3, 3))).astype(bool)
            if t < 5:   # the black around the opening iris
                muted &= f.max(2) > 40
            n, lab, st, _ = cv2.connectedComponentsWithStats(muted.astype(np.uint8), connectivity=4)
            muted = np.isin(lab, [i for i in range(1, n) if st[i, 4] >= 30])   # not the edges of confetti
            big = cv2.morphologyEx(muted.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17)))
            n, lab, st, _ = cv2.connectedComponentsWithStats(big, connectivity=8)
            solid = np.zeros((H, W), np.uint8)
            for i in range(1, n):
                part = (lab == i).astype(np.uint8)
                if (part & muted).sum() > 260:
                    outline, _ = cv2.findContours(part, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                    hull = cv2.convexHull(np.concatenate(outline))
                    if cv2.contourArea(hull) < 2.2 * part.sum():
                        cv2.fillConvexPoly(solid, hull, 1)
                    else:
                        cv2.drawContours(solid, outline, -1, 1, -1)
            n, lab, st, _ = cv2.connectedComponentsWithStats(front & (1 - always), connectivity=8)
            # confetti is small and compact; long thin bits are seams of the old letters
            front = np.isin(lab, [i for i in range(1, n) if st[i, 4] >= 5 and (st[i, 4] > max(250, 8 * max(st[i, 2:4])) or max(st[i, 2:4]) < 17)]).astype(np.uint8)
            if lo == 1 and t < 5:
                solid |= cv2.morphologyEx((f.max(2) < 14).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9)))
            if t in covers:   # not the first frames, which open from black
                front, solid = covers[t], 0
            mask = cv2.GaussianBlur((front | solid).astype(np.float32), (3, 3), 0)[..., None]
            scene = np.full((H, W, 3), 255.0)
            scene += (rim - scene) * edge[..., None]
            face = grad + (255 - grad) * dots[..., None]
            scene += (face - scene) * body[..., None]
            new[t] = np.clip(scene * (1 - mask) + f * mask, 0, 255).round()
    return [t for lo, hi, _ in GIANTS for t in range(lo, hi)]


# --- the logo ---
GRAIN = 4


def logo_canvas(old):
    """The English logo in frame 292's coordinates, GRAIN times its resolution; PORTABLE is the original's."""
    out = np.zeros((H * GRAIN, W * GRAIN, 4))
    top = gfx_xmb.logo(1.98 * GRAIN)
    h, w = top.shape[:2]
    x, y = round(240 * GRAIN - w / 2), 32 * GRAIN
    strip = old[292].astype(np.float32).copy()
    a = (strip.min(2) < 246).astype(np.uint8)
    a[:183] = 0
    a = cv2.morphologyEx(a, cv2.MORPH_CLOSE, np.ones((9, 9)))
    a = cv2.GaussianBlur(cv2.erode(a, np.ones((3, 3))).astype(np.float32), (3, 3), 0)
    strip = np.concatenate([strip / 255 * a[..., None], a[..., None]], 2)
    out[:] = cv2.resize(strip, (W * GRAIN, H * GRAIN), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    out[y:y + h, x:x + w] = top + out[y:y + h, x:x + w] * (1 - top[..., 3:])
    return out


def stretch(sx, sy, cx=240, cy=127.5):
    """Frame 292's logo scaled about its middle, the middle put at cx, cy."""
    return np.array([[sx, 0, cx - 240 * sx], [0, sy, cy - 127.5 * sy], [0, 0, 1]], float)


# width and height of the logo where the original pulls it about, against frame 292
PULLED = {262: (2.9, 2.9), 263: (1.49, 1.49), 264: (.94, .94), 265: (.66, .66), 266: (.53, .53), 267: (.49, .49), 268: (.64, .64),
          269: (.88, .88), 314: (1.33, .83), 315: (1.71, .69), 316: (2.1, .54), 317: (2.5, .47), 318: (2.55, .45), 319: (1.11, 2.16),
          320: (.47, 2.7), 321: (.21, 2.8), 322: (.14, 3.0), 323: (.2, 2.85), 324: (.5, 2.9), 325: (1.2, 2.9), 326: (2.6, 2.95),
          327: (.53, .83), 328: (.174, .27), 329: (.096, .14), 330: (.096, .3), 331: (.1, 2.46), 332: (.096, 2.5), 333: (.174, 2.45),
          334: (.67, 1.36), 335: (1.0, .59), 336: (1.09, .28), 337: (1.11, .127)}
# four bounces: first frame, centres (x, y, reach), strength frame by frame
BOUNCES = ((278, ((80, 130, 150),), (.18, .33, .42, .33, .18)), (284, ((410, 80, 150),), (.15, .3, .4, .3, .15)),
           (297, ((70, 70, 130), (420, 60, 120)), (.22, .36, .28, .14)), (302, ((240, 135, 230),), (.18, .34, .45, .34, .18)))


def logo_shot(old, new, canvas):
    ys, _ = np.mgrid[0:H, 0:W]
    for t in range(262, 338):
        f = old[t].astype(np.float32)
        sx, sy = PULLED.get(t) or (lambda s: (s, s))(np.interp(t, [270, 276, 292, 313], [1.005, 1.012, 1, .95]))
        m = stretch(sx, sy)
        ink = cv2.morphologyEx((f.min(2) < 238).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5)))
        arrow = np.zeros((H, W), np.float32)
        if t >= 327:   # a red arrow shoots through: it stays in front
            red = (f[..., 0] > 225) & (np.abs(f[..., 1] - f[..., 2]) < 26) & (f[..., 0] - f[..., 1] > 40) & (np.abs(ys - 134) < 24)
            red = cv2.morphologyEx(red.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 5)))
            n, lab, st, _ = cv2.connectedComponentsWithStats(red)
            red = np.isin(lab, [i for i in range(1, n) if st[i, 2] > 40])   # wide parts only: the logo has reds of its own
            arrow = cv2.GaussianBlur(cv2.dilate(red.astype(np.uint8), np.ones((3, 3))).astype(np.float32), (3, 3), 0)
            ink &= (arrow < 0.01).astype(np.uint8)
        # the Japanese logo: every blob that reaches into its middle; small stars elsewhere stay
        n, lab, st, _ = cv2.connectedComponentsWithStats(ink)
        x0, x1, y0, y1 = 240 - 150 * sx, 240 + 150 * sx, 130 - 85 * sy, 130 + 85 * sy
        core = lab[max(0, int(y0)):int(y1) + 1, max(0, int(x0)):int(x1) + 1]
        gone = np.isin(lab, [i for i in np.unique(core) if i])
        gone = cv2.dilate(gone.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
        f = np.where(gone[..., None] > 0, 255, f)
        bulge = [(x, y, r, s[t - at]) for at, spots, s in BOUNCES if 0 <= t - at < len(s) for x, y, r in spots]
        paste(f, warp(canvas, m, GRAIN, bulge))
        f = f * (1 - arrow[..., None]) + old[t] * arrow[..., None]
        new[t] = f.clip(0, 255).round()
    return list(range(262, 338))


def closing(old, new, canvas):
    """2142-2273: the logo fades in over the cast, who blur; then all fades to white."""
    first, last = 2142, 2274
    art = old[2141].astype(np.float32)

    def place(t):
        s = (345 + (t - 2200) * 0.3136) / 360
        return stretch(s, s, 247.5, 132.5)
    # where the Japanese logo is, from its shape in frame 292
    shape = cv2.morphologyEx((old[292].min(2) < 240).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9)))
    shape = cv2.dilate(shape, np.ones((9, 9))).astype(np.float32)
    grey = cv2.cvtColor(old[2141], cv2.COLOR_RGB2GRAY)
    m = np.eye(2, 3, dtype=np.float32)
    for t in range(first, last):
        f = old[t].astype(np.float32)
        zone = cv2.warpPerspective(shape, place(t), (W, H))
        out = (zone < 0.02).astype(np.uint8)
        # the cast behind it: frame 2141 moved, blurred and faded until it matches what shows around the logo
        if t < 2236:
            try:
                g = cv2.cvtColor(old[t], cv2.COLOR_RGB2GRAY)
                _, m = cv2.findTransformECC(cv2.GaussianBlur(grey, (0, 0), 3), cv2.GaussianBlur(g, (0, 0), 3), m, cv2.MOTION_AFFINE,
                                            (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 1e-4), out, 5)
            except cv2.error:
                pass   # keeps the map of the frame before
        moved = cv2.warpAffine(art, m, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
        best = None
        for sigma in (0, 1, 1.5, 2, 2.5, 3, 3.5, 4, 5, 6, 7, 9, 12):
            b = cv2.GaussianBlur(moved, (0, 0), sigma) if sigma else moved
            x, y = b[out > 0].ravel(), f[out > 0].ravel()
            k, c = np.polyfit(x[::7], y[::7], 1)
            e = np.abs(k * x + c - y).mean()
            if best is None or e < best[0]:
                best = e, k, c, b
        _, k, c, b = best
        k = min(max(k, 0), 1)
        back = k * b + c
        seen = out.astype(np.float32)   # what it still misses around the logo goes on smoothly under it: no seam
        miss = cv2.GaussianBlur((f - back) * seen[..., None], (0, 0), 14) / (cv2.GaussianBlur(seen, (0, 0), 14)[..., None] + 1e-3)
        back = (back + miss).clip(0, 255)
        fade = min(1, max(0, (t - 2142) / 12))
        layer = warp(canvas, place(t), GRAIN)
        layer = layer * fade
        soft = cv2.GaussianBlur(zone, (9, 9), 0)[..., None]
        scene = f * (1 - soft) + back * soft
        white = 1 - k if t > 2236 else 0   # the logo pales with the rest
        layer[..., :3] = layer[..., :3] * (1 - white) + layer[..., 3:] * white
        paste(scene, layer)
        new[t] = scene.clip(0, 255).round()
    return list(range(first, last))


# --- name cards ---
BLUE, PINK, RED, PURPLE, GREEN = (62, 92, 214), (240, 98, 190), (226, 48, 50), (164, 66, 226), (40, 186, 84)
# reference frame, box of the Japanese there, frames; colour; [(text, middle x, y, width, height, degrees)] of the plates
CARDS = {
    "akihisa": (365, (28, 150, 242, 257), (344, 433), BLUE, (("Akihisa Yoshii", 134, 185, 222, 56, 4), ("CV. Hiro Shimono", 149, 234, 166, 34, 4))),
    "mizuki": (480, (212, 148, 433, 257), (433, 518), PINK, (("Mizuki Himeji", 319, 188, 218, 56, -6), ("CV. Hitomi Harada", 325, 231, 222, 34, -6))),
    "yuji": (740, (26, 150, 258, 257), (698, 776), RED, (("Yuji Sakamoto", 143, 187, 236, 58, -6), ("CV. Tatsuhisa Suzuki", 156, 231, 212, 34, -6))),
    "kota": (805, (28, 142, 266, 252), (779, 867), PURPLE, (("Kota Tsuchiya", 144, 176, 234, 58, -6), ("CV. Koki Miyata", 164, 222, 212, 34, -6))),
    "yuko": (910, (46, 164, 218, 252), (875, 964), RED, (("Yuko Kinoshita", 131, 193, 178, 48, 0), ("CV. Emiri Kato", 131, 235, 178, 32, 0))),
    "hideyoshi": (910, (258, 164, 442, 252), (873, 964), GREEN, (("Hideyoshi Kinoshita", 349, 193, 188, 48, 0), ("CV. Emiri Kato", 349, 235, 188, 32, 0)))}
# frames where too little of a card shows to be found: how far it is from its place in the reference frame
SHIFT = {"akihisa": {344: -214, 432: 408}, "mizuki": {516: 15, 517: 15}, "yuji": {698: -14, 699: -13, 700: -13, 701: -13, 775: 409},
         "kota": {779: -190, 864: 231, 865: 336, 866: 432}, "yuko": {875: -205, 876: -112}, "hideyoshi": {873: -399, 874: -270}}
# signs with a plain ground of their own: the Japanese strokes go in the ground's colour, the English is written on it
SIGNS = {
    "minami": (1230, (155, 86, 462, 212), (1206, 1246),(255, 190, 165), (243, 122, 55),
               (("Minami Shimada", 308, 121, 292, 62, 0, 40), ("CV. Kaori Mizuhashi", 318, 183, 270, 36, 0, 25))),
    "miharu": (1268, (50, 122, 337, 247), (1242, 1282),(255, 118, 118), (225, 45, 55),
               (("Miharu Shimizu", 192, 161, 268, 62, -1, 38), ("CV. Ayana Taketatsu", 200, 221, 246, 36, -1, 24))),
    "shoko": (1300, (168, 98, 447, 210), (1281, 1317),(255, 178, 250), (236, 60, 205),
              (("Shoko Kirishima", 305, 128, 262, 60, 0, 36), ("CV. Tomomi Isomura", 313, 183, 236, 34, 0, 23))),
    "nishimura": (1330, (121, 30, 330, 114), (1320, 1339),(190, 150, 238), (150, 95, 220),
                  (("Soichi Nishimura", 222, 56, 200, 46, 0, 26), ("CV. Akio Otsuka", 230, 99, 180, 28, 0, 19))),
    "todo": (1330, (150, 140, 390, 226), (1311, 1339),(140, 165, 235), (80, 115, 215),
             (("Kaoru Todo", 268, 164, 222, 46, 0, 30), ("CV. Kaori Nakamura", 282, 208, 208, 28, 0, 19)))}
# frames where a sign is too small, flat or faint to be found: its (width, height) against the reference frame, then its shift.
# None: hidden behind another sign. The pale names on the floor pass in 2-4 frames each and stay.
STANDS = {"minami": {1206: (.33, .33, 185, 65), 1207: (.42, .42, 139, 21), 1208: (.55, .55, 107, 30), 1209: (.6, .6, 95, 11), 1245: (1.95, 1.95, -221, 66)},
          "miharu": {1242: (.27, .14, 175, 44), 1243: (.27, .18, 177, 34), 1244: (.28, .23, 176, 22), 1245: (.295, .27, 169, 7)},
          "shoko": {1281: (.25, .11, 180, 52), 1282: (.255, .15, 179, 41), 1283: (.27, .23, 172, 15)},
          "nishimura": {1320: (.68, .57, 75, 78)},"todo": {1311: (.4, .2, 144, 0), 1312: (.38, .28, 153, -14), 1313: (.4, .33, 142, -22), 1317: None}}
CG = 3   # grain of the card canvases


def tilted(mask, x, y, degrees):
    m = cv2.getRotationMatrix2D((x * CG, y * CG), -degrees, 1)
    return cv2.warpAffine(mask, m, (mask.shape[1], mask.shape[0]), flags=cv2.INTER_LINEAR)


def word(text, x, y, room, tall, size, degrees):
    """Coverage of one line centred on x, y, at most room px wide."""
    f = gfx.font("ui-black.ttf", round(size * CG))
    box = f.getbbox("H")
    wide, cap = f.getlength(text), box[3] - box[1]
    k = min(1, room * CG / wide)
    assert k > 0.7, f"{text}: {k:.2f}"
    im = Image.new("L", (int(wide) + 1, round(tall * CG)), 0)
    ImageDraw.Draw(im).text((0, (im.height - cap) / 2 - box[1]), text, font=f, fill=255)
    im = im.resize((round(im.width * k), im.height), Image.LANCZOS)
    page = np.zeros((H * CG, W * CG), np.float32)
    px, py = round(x * CG - im.width / 2), round(y * CG - im.height / 2)
    page[py:py + im.height, px:px + im.width] = np.asarray(im, np.float32) / 255
    return tilted(page, x, y, degrees)


def layer_over(base, cover, colour):
    a = cover[..., None]
    c = np.array([*colour, 255], np.float32) / 255
    return c * a + base * (1 - a)


def plate_canvas(colour, plates):
    """Name and actor on plates with cut corners and a white rim, like the signs in the movie's second half."""
    out = np.zeros((H * CG, W * CG, 4), np.float32)
    shapes = []
    for text, x, y, w, h, deg in plates:
        m = np.zeros((H * CG, W * CG), np.uint8)
        c, w2, h2 = h / 4, w / 2, h / 2
        pts = [(-w2 + c, -h2), (w2 - c, -h2), (w2, -h2 + c), (w2, h2 - c), (w2 - c, h2), (-w2 + c, h2), (-w2, h2 - c), (-w2, -h2 + c)]
        cv2.fillPoly(m, [np.array([((x + a) * CG * 16, (y + b) * CG * 16) for a, b in pts]).round().astype(np.int32)], 255, cv2.LINE_AA, 4)
        shapes.append(tilted(m.astype(np.float32) / 255, x, y, deg))
    both = np.maximum(*shapes)
    out = layer_over(out, both, (255, 255, 255))
    inner = cv2.erode(both, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5 * CG // 2 * 2 + 1,) * 2))
    out = layer_over(out, inner, colour)
    for (text, x, y, w, h, deg) in plates:
        size = h * 0.62
        size *= min(1, (w - 16) * CG / gfx.font("ui-black.ttf", round(size * CG)).getlength(text) / 0.8)   # smaller before narrower
        out = layer_over(out, word(text, x, y, w - 16, h, size, deg), (255, 255, 255))
    return out


_seen = {}


def features(old, t):
    if t not in _seen:
        g = cv2.resize(cv2.cvtColor(old[t], cv2.COLOR_RGB2GRAY), None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        _seen[t] = cv2.SIFT_create(2500, contrastThreshold=0.02).detectAndCompute(g, None)
    return _seen[t]


def track(old, ref, box, frames, free):
    """{frame: 3x3 map from the reference frame}: shift only, or with scale and turn where free."""
    k, d = features(old, ref)
    i = [j for j, p in enumerate(k) if box[0] <= p.pt[0] / 2 <= box[2] and box[1] <= p.pt[1] / 2 <= box[3]]
    kp, d = np.float32([k[j].pt for j in i]) / 2, d[i]
    out = {}
    for t in range(*frames):
        k2, d2 = features(old, t)
        if d2 is None or len(k2) < 8:
            continue
        good = [a for a, b in cv2.BFMatcher().knnMatch(d, d2, k=2) if a.distance < 0.8 * b.distance]
        if len(good) < 6:
            continue
        p, q = kp[[g.queryIdx for g in good]], np.float32([k2[g.trainIdx].pt for g in good]) / 2
        m, ok = cv2.estimateAffinePartial2D(p, q, ransacReprojThreshold=1.5)
        if m is None or ok.sum() < 24:
            continue
        if not free:
            ok = ok.ravel() > 0
            m = np.float64([[1, 0, 0], [0, 1, 0]])
            m[:, 2] = np.median(q[ok] - p[ok], 0)
        out[t] = np.vstack([m, [0, 0, 1]])
    return out


def smooth(maps):
    """Runs of nearly still frames follow a line: no trembling."""
    keys, out = sorted(maps), dict(maps)
    for t in keys:
        near = [u for u in range(t - 3, t + 4) if u in maps and np.abs(maps[u] - maps[t]).max() < 3]
        if len(near) == 7:
            out[t] = np.mean([maps[u] for u in near], 0)
    return out


STRIPES = ((255, 205, 230), (255, 242, 205), (205, 246, 255), (226, 205, 255), (226, 255, 205))


def cards(old, new):
    done = []
    for name, (ref, box, frames, colour, plates) in CARDS.items():
        maps = track(old, ref, box, frames, False)
        for t, dx in SHIFT[name].items():
            maps[t] = np.array([[1, 0, dx], [0, 1, 0], [0, 0, 1]], float)
        maps = smooth(maps)
        if name == "hideyoshi":
            maps[875] = np.array([[1.08, 0, -231], [0, 1, 0], [0, 0, 1]])   # drawn wider in this one frame
        canvas = plate_canvas(colour, plates)
        for t in range(*frames):
            if t not in maps:   # mizuki, behind the stripes
                maps[t] = maps[t - 1]
            layer = warp(canvas, maps[t], CG)
            f = new[t].astype(np.float32)
            if name == "yuji" and t < 711:   # fades in over the scene before
                a = np.clip((t - 698) / 12, 0, 1)
                under = old[697] * (1 - a)
                cover = layer[..., 3:]
                f = f * (1 - cover) + (under + layer[..., :3] / np.maximum(cover, 1e-4) * 255 * a) * cover
            elif name == "mizuki" and t >= 509:   # coloured stripes sweep over it
                stripe = np.min([np.abs(old[t].astype(int) - s).max(2) for s in STRIPES], 0) < 16
                stripe = cv2.morphologyEx(stripe.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7)))
                paste(f, layer * (1 - cv2.GaussianBlur(stripe.astype(np.float32), (3, 3), 0))[..., None])
            else:
                paste(f, layer)
            new[t] = f.clip(0, 255).round()
            done.append(t)
    return done


def signs(old, new):
    done = []
    for name, (ref, box, frames, ground, rim, lines) in SIGNS.items():
        maps = track(old, ref, box, frames, True)
        for t, at in STANDS[name].items():
            maps[t] = at and np.array([[at[0], 0, at[2]], [0, at[1], at[3]], [0, 0, 1]], float)
        x0, y0, x1, y1 = box
        r = old[ref].astype(int)
        # the ground's own colour, and the strokes: what differs from it
        near = np.abs(r[y0:y1, x0:x1] - ground).max(2) < 40
        ground = np.median(r[y0:y1, x0:x1][near], 0)
        strokes = np.zeros((H, W), np.uint8)
        strokes[y0:y1, x0:x1] = np.abs(r[y0:y1, x0:x1] - ground).max(2) > 9
        # only inside the sign, not on its border
        inside = np.zeros((H, W), np.uint8)
        plain = cv2.morphologyEx((np.abs(r - ground).max(2) < 40).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((3, 3)))
        outline, _ = cv2.findContours(plain, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(inside, [max(outline, key=cv2.contourArea)], -1, 1, -1)
        strokes = cv2.dilate(strokes, np.ones((3, 3))) & cv2.erode(inside, np.ones((5, 5)))
        strokes[:y0], strokes[y1:], strokes[:, :x0], strokes[:, x1:] = 0, 0, 0, 0
        clean = cv2.resize(strokes.astype(np.float32), None, fx=CG, fy=CG, interpolation=cv2.INTER_LINEAR)
        canvas = np.zeros((H * CG, W * CG, 4), np.float32)
        canvas = layer_over(canvas, clean, ground)
        for text, x, y, room, tall, deg, size in lines:
            w = word(text, x, y, room, tall, size, deg)
            canvas = layer_over(canvas, cv2.dilate(w, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * CG + 1,) * 2)), rim)
            canvas = layer_over(canvas, w, (255, 255, 255))
        for t in range(*frames):
            if maps[t] is None:
                continue
            layer = warp(canvas, maps[t], CG)
            f = new[t].astype(np.float32)
            if name == "minami" and t < 1216:   # fades in over the scene before
                a = np.clip((t - 1204) / 11, 0, 1)
                cover = layer[..., 3:]
                f = f * (1 - cover) + (old[1204] * (1 - a) + layer[..., :3] / np.maximum(cover, 1e-4) * 255 * a) * cover
            else:
                paste(f, layer)
            new[t] = f.clip(0, 255).round()
            done.append(t)
    return done


def redraw(old):
    new = old.copy()
    canvas = logo_canvas(old)
    parts = [(closing, canvas), (logo_shot, canvas), (giants,), (cards,), (signs,)]   # no two touch the same frame
    with ThreadPoolExecutor(5) as pool:
        done = [t for d in pool.map(lambda p: p[0](old, new, *p[1:]), parts) for t in d]
    return new, sorted(set(done))
