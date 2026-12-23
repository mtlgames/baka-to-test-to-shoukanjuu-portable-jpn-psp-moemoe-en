"""達成率 on the dark circle of the album (1152_04) and scene replay (1152_08): text on artwork, so not a gfx.py row.
Also the extras menu heading (1152_00).

    python -X utf8 tools/gfx_extras.py      # -> gfx/out/1152_00.png, 1152_04.png, 1152_08.png
"""
import numpy as np

import gfx

X, Y, W, H = 91, 88, 44, 16   # centred on the Japanese, left of the square at x=136
CIRCLE, GREY = (55, 57, 66, 255), (185, 186, 188, 255)


def main():
    st = {"gap": 0, "squeeze": 0.75, "slant": 0, "outline": [], "font": "ui-bold.ttf", "size": 9.5, "fill": GREY}
    gfx.OUT.mkdir(exist_ok=True)
    for pic in ("1152_04", "1152_08"):
        idx, pal = gfx.original(pic)[0].copy(), gfx.original(pic)[1]
        under = np.tile(np.array(CIRCLE) / 255, (H, W, 1))
        t = gfx.text_layer((W, H), "Completion", st, "c")
        idx[Y:Y + H, X:X + W] = gfx.to_index(t + under * (1 - t[..., 3:]), pal)
        gfx.save(idx, pal, gfx.OUT / f"{pic}.png")


# The extras menu heading (1152_00): OMAKE -> EXTRA, drawn as polygons in the original's condensed capitals. MENU is left alone.
# Glyphs are (width, outline, hole) on a cap height of 76; each column is then stretched down to the original's curved baseline.
TOP, SPLIT, SS = 9, 44, 4
GLYPHS = {
    "E": (32, [(0, 0), (32, 0), (32, 17), (13, 17), (13, 29), (29, 29), (29, 45), (13, 45), (13, 59), (32, 59), (32, 76), (0, 76)], []),
    "X": (40, [(0, 0), (15, 0), (20, 22), (25, 0), (40, 0), (28, 37), (40, 76), (25, 76), (20, 53), (15, 76), (0, 76), (12, 37)], []),
    "T": (36, [(0, 0), (36, 0), (36, 17), (24.5, 17), (24.5, 76), (11.5, 76), (11.5, 17), (0, 17)], []),
    "R": (37, [(0, 0), (22, 0), (30, 2), (35, 9), (36, 18), (36, 27), (34, 36), (28, 42), (37, 76), (23, 76), (16, 47), (13, 47),
               (13, 76), (0, 76)], [(13, 15), (19, 15), (22, 18), (23, 23), (22, 29), (19, 32), (13, 32)]),
    "A": (42, [(0, 76), (11, 0), (31, 0), (42, 76), (28, 76), (26, 61), (16, 61), (14, 76)], [(18, 46), (21, 20), (24, 46)]),
}
BASELINE = [(87, 62), (130, 74), (180, 81), (220, 85), (272, 84), (315, 79.5), (354, 71), (394, 61)]


def heading():
    from PIL import Image, ImageDraw
    from scipy.ndimage import binary_dilation, distance_transform_edt, gaussian_filter, uniform_filter

    idx, pal = gfx.original("1152_00")[0].copy(), gfx.original("1152_00")[1]
    h, w = 100, 266   # the part that is repainted
    a = pal[idx[:h, :w]][..., :3].astype(float)
    y, x = np.mgrid[:h, :w]
    inside = y < 93.6 - 0.001 * (x - 240.0) ** 2 - 1   # above the pale arc under the title

    # wipe OMAKE and its shadow: smooth fill from the pink around it, then the 9 px dot grid back on top
    letters = (a.min(2) > 235) & (x > 40) & (x < 258) & (y > 5) & (y < 88)
    letters |= (a[..., 1] > 205) & (a[..., 2] < 180) & (x < 258) & (y < 88)
    hole = binary_dilation(letters, iterations=7) & inside
    fill, known = np.where(hole[..., None], 0, a), (inside & ~hole).astype(float)
    weight = known.copy()
    for _ in range(2000):
        total = uniform_filter(fill * weight[..., None], (3, 3, 1), mode="nearest")
        count = uniform_filter(weight, 3, mode="nearest")
        fill = np.where(hole[..., None], total / np.maximum(count, 1e-9)[..., None], a)
        weight = np.where(hole, (count > 1e-6).astype(float), known)
    grain = a - uniform_filter(a, (9, 9, 1))
    clean = inside & ~binary_dilation(letters, iterations=11)
    for dy in range(9):
        for dx in range(9):
            phase = (y % 9 == dy) & (x % 9 == dx)
            fill[phase & hole] += np.median(grain[phase & clean], 0)

    curve = np.poly1d(np.polyfit(*zip(*BASELINE), 2))
    mask = Image.new("L", (w * SS, h * SS), 0)
    d = ImageDraw.Draw(mask)
    left = 49
    for ch in "EXTRA":
        width, *shapes = GLYPHS[ch]
        for shape, ink in zip(shapes, (255, 0)):
            pts = []
            for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
                for t in np.linspace(0, 1, 24, endpoint=False):
                    px, py = left + x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
                    pts.append((px * SS, (TOP + py / 76 * (curve(px) - TOP)) * SS))
            if pts:
                d.polygon(pts, fill=ink)
        left += width + 4
    m = np.asarray(mask, float) / 255

    def small(v):
        return v.reshape(h, SS, w, SS).mean((1, 3))

    face = small(m)
    rim = small(np.clip(1.0 * SS + 0.5 - distance_transform_edt(m < 0.5), 0, 1))
    shade = np.clip(gaussian_filter(binary_dilation(rim > 0.5, iterations=1).astype(float), 2.2), 0, 1) * 0.55

    def paint(under, cover, colour):
        return under + (np.asarray(colour, float) - under) * cover[..., None]

    out = paint(fill, shade * inside, (205, 70, 100))
    out = paint(out, rim, (255, 252, 240))
    out = np.where((y >= SPLIT)[..., None], paint(out, face, (255, 233, 109)), paint(out, face, (255, 255, 255)))
    changed = hole | (rim > 0) | ((shade > 0.02) & inside)
    rgba = np.concatenate([out / 255, np.ones((h, w, 1))], 2)
    idx[:h, :w] = np.where(changed, gfx.to_index(rgba, pal), idx[:h, :w])
    gfx.save(idx, pal, gfx.OUT / "1152_00.png")


if __name__ == "__main__":
    main()
    heading()
