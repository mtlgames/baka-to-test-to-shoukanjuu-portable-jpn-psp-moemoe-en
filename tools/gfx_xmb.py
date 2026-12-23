"""The console menu's pictures, ICON0.PNG and PIC1.PNG (docs/re/graphics.md X1): English logo and copyright line.

    python -X utf8 tools/gfx_xmb.py     # -> gfx/xmb/ICON0.PNG, PIC1.PNG, from the originals on the disc

Both keep the byte size of the original (zeros after the PNG's end): union.cpk entry 1154, the save data's copy, is the two
files glued together and the game knows their sizes."""
import io

import cv2
import numpy as np
from PIL import Image

import build
import gfx

OUT = gfx.ROOT / "gfx/xmb"
FOLDERS = ("/PSP_GAME/", "/PSP_GAME/INSDIR/", "/PSP_GAME/USRDIR/DATA/")
COPYRIGHT = "© 2011 Kenji Inoue / PUBLISHED BY ENTERBRAIN, INC. / Baka and Test 2 Production Committee  © Kenji Inoue / Kadokawa Shoten"


def scaled(name, k):
    s = gfx.style(name)
    return {**s, "size": s["size"] * k, "outline": [(w * k, c) for w, c in s["outline"]]}


def logo(k):
    """Premultiplied RGBA of the title screen's English logo without PORTABLE, k = 1: 180 x 68 (gfx/title.tsv)."""
    w, h1, h2, low = round(180 * k), round(35 * k), round(33 * k), round(32 * k)
    out = np.zeros((low + h2, w, 4))
    for y, h, text, name in ((0, h1, "BAKA AND TEST", "logo-top"), (low, h2, "Summon the Beasts", "logo-low")):
        t = gfx.text_layer((w, h), text, scaled(name, k), "c")
        out[y:y + h] = t + out[y:y + h] * (1 - t[..., 3:])
    return out


def paste(rgb, layer, x, y):
    h, w = layer.shape[:2]
    rgb[y:y + h, x:x + w] = layer[..., :3] * 255 + rgb[y:y + h, x:x + w] * (1 - layer[..., 3:])


def icon(rgb):
    """The logo sits on a vertical gradient with dots every 8 px: that ground is rebuilt from the card's clean pixels."""
    ys, xs = np.mgrid[0:80, 0:144]
    card = (xs > 5) & (xs < 138) & (ys > 5) & (ys < 74) & (xs + ys > 22) & (143 - xs + ys > 22)
    ink = cv2.dilate((card & (np.ptp(rgb, 2) > 95)).astype(np.uint8), np.ones((9, 9))) > 0
    clean, dirty = card & ~ink, card & ink & (ys < 57)
    for c in range(3):
        k = np.polyfit(ys[clean], rgb[..., c][clean], 2)
        rest = rgb[..., c] - np.polyval(k, ys)
        dots = np.array([[np.median(rest[clean & (ys % 8 == j) & (xs % 8 == i)]) for i in range(8)] for j in range(8)])
        rgb[..., c][dirty] = (np.polyval(k, ys) + dots[ys % 8, xs % 8])[dirty]
    paste(rgb, logo(0.72), 7, 8)


def pic(rgb):
    rgb[155:191, 5:168] = 255
    rgb[188:216, 20:150] = 255
    cv2.circle(rgb_ := np.full((272, 480, 3), 255, np.uint8), (157 * 16 + 5, 162 * 16 + 8), 88, (255, 182, 232), -1, cv2.LINE_AA, 4)
    rgb[155:171, 148:168] = rgb_[155:171, 148:168]
    # the copyright line: grey-edged white letters over the artwork
    band = np.zeros(rgb.shape[:2], np.uint8)
    edge = (np.ptp(rgb, 2) < 14) & (rgb.max(2) < 215)
    band[257:271] = cv2.dilate(edge.astype(np.uint8), np.ones((3, 3)))[257:271]
    rgb[:] = cv2.inpaint(rgb.astype(np.uint8), band, 3, cv2.INPAINT_TELEA)
    paste(rgb, logo(0.87), 7, 156)
    st = {"font": "ui.ttf", "size": 9, "fill": gfx.WHITE, "gap": 0, "squeeze": 0.75, "slant": 0, "outline": [(1.3, (60, 60, 65, 255))]}
    paste(rgb, gfx.text_layer((476, 16), COPYRIGHT, st, "c"), 2, 256)


def png(rgb, size):
    out = io.BytesIO()
    Image.fromarray(np.clip(rgb.round(), 0, 255).astype(np.uint8)).save(out, "PNG", optimize=True)
    assert out.tell() <= size, f"{out.tell()} bytes, the original has {size}"
    return out.getvalue().ljust(size, b"\0")


def edits(old_1154):
    """{disc path or union.cpk entry: bytes} from gfx/xmb."""
    icon0, pic1 = ((OUT / n).read_bytes() for n in ("ICON0.PNG", "PIC1.PNG"))
    out = {(f + n, None): b for f in FOLDERS for n, b in (("ICON0.PNG", icon0), ("PIC1.PNG", pic1))}
    return out | {("union.cpk", 1154): icon0 + pic1 + old_1154[len(icon0) + len(pic1):]}


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw in (("ICON0.PNG", icon), ("PIC1.PNG", pic)):
        path = FOLDERS[0] + name
        old = build.disc(path)[path]
        a = np.asarray(Image.open(io.BytesIO(old)).convert("RGB")).astype(float).copy()
        draw(a)
        (OUT / name).write_bytes(png(a, len(old)))
        print(name)
