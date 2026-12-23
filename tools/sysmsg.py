"""The pictures of pr.bin in English (docs/re/graphics.md P1-P4): system messages, button prompts, the title's (c) line.

    python -X utf8 tools/sysmsg.py show OUT.png     # the three sheets as the build makes them

P1: the game joins each save/load/confirm message from up to 8 picture fragments (sprite table 4) listed in a record per
message at 0x143AE0; some messages add lines whose fragments and positions are constants in code. English word order can't
use the Japanese fragments, so the sheet is drawn new, one sprite per line of English, and records and constants follow."""
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import atlas
import cpkx
import gfx
import unpics

V = 0xC0                # file offset - vaddr in the ELF
RECORDS = 0x143AE0      # 50 x 20 s16: .. box x, y, w, h (2-5), text offset (10), extra lines (11), 8 sprites (12-19; 83 = none)
NONE = 83
SS = 4
SIZE = 14               # px of the message font: at 14.5 the texts no longer fit the sheet
DIGITS, YES, NO = 17, 18, 19     # sprites the code uses by number
# phrases that several messages share are parts of their own, or the sheet overflows
PLAYABLE, COMPLETE, MEDIA, CHECKING, DELETE = " is now playable!", " complete.", "storage media", "Checking the ", "Delete the current "
RETURN, SAVE = ("Return to ", "the title screen?"), "Save the game?"
FULL, START = "Not enough free space.", "Start the game anyway?"
STOP = "Stop checking for data?"

MESSAGES = [
    RETURN, RETURN, ("Return to ", "Extras?"), "Please enter a name.", "Use this name?", "Is this OK?",                        # 0-5
    (CHECKING, MEDIA, "..."), "Saving...", SAVE, "Data already exists. Overwrite it?", ("Save", COMPLETE),                    # 6-10
    "Loading...", "Load this data?", "Load the data?", ("Load", COMPLETE), "There is no data to load.",                       # 11-15
    "The data is corrupted and could not be loaded.", FULL, FULL, START, START, STOP, STOP, FULL,                             # 16-23
    "Save your progress so far?", "Save your results?", RETURN, "Create new data?", "Create new data?",                       # 24-28
    (DELETE, "data and create new data?"), (CHECKING, "game data", "..."), "Install the game data?", "Installing...",         # 29-32
    ("Installation", COMPLETE), FULL, "Already installed.", "Stop installing?", ("Quick save", COMPLETE), "Quick load?",       # 33-38
    "Skip the prologue?",                                                                                                     # 39
    *((n, PLAYABLE) for n in ("Akihisa Yoshii", "Mizuki Himeji", "Minami Shimada", "Yuji Sakamoto", "Hideyoshi Kinoshita",
                              "Kota Tsuchiya", "Shoko Kirishima", "Yuko Kinoshita", "Miharu Shimizu")),                       # 40-48
    "Start the match over?",                                                                                                  # 49
]
PAUSE = ["Save", "Load", "Options", "Screenshot", "Back to Title", "Back to Extras"]
# extra lines: [(address of "ori a0, zero, SPRITE", the Japanese sprite, English or None)], [(address of "ori rN, zero, x", old x)], lines
# of text for the width ("000" = the digits), pixels the callee adds to x
KEEP_IN = ("Do not remove the ", MEDIA, "or turn off the power.")
SPACE = ("Saving needs at least", "000", " KB of free space.")
INSTALL = ("Installing the game data", "needs at least ", "00", " MB", "of free space.")   # three lines: the window is made for them
EXTRA = [
    ([(0x83C24, 0x10, KEEP_IN[0]), (0x83C3C, 0x24, KEEP_IN[1]), (0x83C60, 0x25, KEEP_IN[2])],
     [(0x84010, 0x78), (0x842D8, 0x78)], [KEEP_IN[:2], KEEP_IN[2:]], 0),
    ([(0x83B48, 0x26, SPACE[0]), (0x83B60, 0x10, None), (0x83B74, 0x29, None), (0x83BAC, 0x2B, SPACE[2]), (0x83BC0, 0x2A, None),
      (0x83BD4, 0x27, None)],
     [(0x84064, 0x6E), (0x840A4, 0x6E), (0x840F4, 0x6E), (0x8415C, 0x6E)], [SPACE[:1], SPACE[1:]], 5),
    ([(0x83CAC, 0x3F, INSTALL[0]), (0x83CD4, 0x10, INSTALL[1]), (0x83CE8, 0x29, None), (0x83D10, 0x2C, INSTALL[3]), (0x83D24, 0x2D, None),
      (0x83D48, 0x2E, INSTALL[4]), (0x83D5C, 0x27, None)],
     [(0x841F0, 0x7D), (0x84244, 0x7D)], [INSTALL[:1], INSTALL[1:4], INSTALL[4:]], 0),
    ([(0x83DAC, 0x42, DELETE), (0x83DC4, 0x3D, "game data"), (0x83DD8, 0x43, None),
      (0x83DFC, 0x44, "and install it again?"), (0x83E10, 0x3E, None), (0x83E24, 0x16, None)],
     [(0x84284, 0x89)], [(DELETE, "game data"), ("and install it again?",)], 0),
    ([(0x84104, 0x1E, START)], [(0x840D0, 0x88)], [(START,)], 0),
    ([(0x8416C, 0x2F, STOP), (0x84180, 0x30, None), (0x84194, 0x31, None), (0x841A8, 0x16, None)], [(0x84138, 0x78)], [(STOP,)], 0),
    ([(0x8432C, 0x32, "Any unsaved data"), (0x84348, 0x34, "will be lost.")], [(0x84308, 0x8C)], [("Any unsaved data",), ("will be lost.",)], 0),
    ([(0x843A4, 0x37, "Any existing data"), (0x843B8, 0x38, None), (0x843D4, 0x39, "will be overwritten."), (0x843E8, 0x3A, None)],
     [(0x84380, 0x89)], [("Any existing data",), ("will be overwritten.",)], 0),
]


def mask(text, font, size, scale=1.0):
    """Coverage 0-1 of a line of text, capitals on rows 2-12 of 16; (picture, advance)."""
    f = ImageFont.truetype(str(gfx.FONTS / font), size * SS)
    w = f.getlength(text) * scale / SS
    im = Image.new("L", (int(f.getlength(text)) + 4 * SS, 20 * SS), 0)
    box = f.getbbox("H")
    ImageDraw.Draw(im).text((SS // 2, 3 * SS // 2 - box[1]), text, font=f, fill=255)
    wide = -(-im.width * scale // SS)
    im = im.resize((int(wide) * SS, im.height), Image.LANCZOS)
    return np.asarray(im, float).reshape(20, SS, -1, SS).mean((1, 3)) / 255, w


def unswizzle(b, w, h):
    return np.frombuffer(b[:w * h], np.uint8).reshape(h // 8, w // 16, 8, 16).transpose(0, 2, 1, 3).reshape(h, w)


def messages(b, elf):
    """P1: the sheet (b), the sprites, the records and the constants in code (elf)."""
    a = unswizzle(b, 256, 240)
    old = np.stack([a & 15, a >> 4], 2).reshape(240, 512)
    old_sprites = atlas.sprites(elf, 4)
    new = np.zeros_like(old)
    x0, y0 = old_sprites[DIGITS][4:]
    for d in range(10):   # one sprite, 10 px a digit; the game's own are taller and stand lower than our letters
        m, adv = mask(str(d), "ui.ttf", SIZE)
        m = np.pad(m, ((0, 0), (round((10 - adv) / 2), 10)))[:16, :10]
        new[y0:y0 + 16, x0 + 10 * d:x0 + 10 * d + 10] = np.rint(m * 14)
    free = [[(0, 512)] for _ in range(15)]
    free[y0 // 16] = [(0, x0 - 2), (x0 + 102, 512)]
    taken, sprites = {}, {k: (0,) * 6 for k in range(NONE) if k != DIGITS}

    def place(k, text, wide=None):
        m, adv = mask(text, "ui.ttf", SIZE)
        w = wide or max(int(adv) + 1, np.flatnonzero(m.any(0))[-1] + 1)   # wider shows as a gap between two pieces of a line
        if wide:
            m = np.pad(m, ((0, 0), (round((wide - adv) / 2), 0)))
        for row in sorted(range(15), key=lambda r: min((e - s for s, e in free[r] if e - s >= w), default=9999)):
            for i, (s, e) in enumerate(free[row]):
                if e - s >= w:
                    assert not m[16:].any() and not m[:, w:].any(), text
                    m = m[:16, :w]
                    new[row * 16:row * 16 + 16, s:s + m.shape[1]] = np.rint(m * 14)
                    free[row][i] = (s + w + 1, e)
                    sprites[k] = (w, 16, w, 16, s, row * 16)
                    return
        sys.exit(f"system messages: no room left on the sheet for {text!r}")

    place(YES, "Yes", 48)
    place(NO, "No", 48)
    numbers = iter(k for k in range(NONE) if k not in (DIGITS, YES, NO))
    parts = [p if isinstance(p, tuple) else (p,) for p in MESSAGES]
    lines = {t for p in parts for t in p} | {t for ids, *_ in EXTRA for _, _, t in ids if t}
    for t in sorted(lines, key=lambda t: (-mask(t, "ui.ttf", SIZE)[1], t)):
        taken[t] = next(numbers)
        place(taken[t], t)

    # the pause menus (two records of 92 bytes at 0x143A28; from +0x1C, sprite of table 3 and x of up to 8 items): items 4 and 5
    # ("title", "extras") are followed by sprite 6 ("back to"), which goes empty
    was, now = atlas.sprites(elf, 3), {}
    for k, t in enumerate(PAUSE):
        if t not in taken:
            taken[t] = -1 - k
            place(taken[t], t)
        now[k] = sprites[taken[t]]
        if taken[t] < 0:
            del sprites[taken[t]]
    now[6] = (1, 16, 1, 16, 511, now[4][5])
    assert not new[now[6][5]:now[6][5] + 16, 511].any()
    atlas.put(elf, 3, now)
    for r in range(2):
        for i in range(8):
            at = 0x143A28 + V + 92 * r + 0x1C + 8 * i
            k, x = struct.unpack_from("<Hh", elf, at)
            if k < 6:
                struct.pack_into("<h", elf, at + 2, x + (was[k][0] + (was[6][0] if k > 3 else 0) - now[k][0]) // 2)

    def width(ts):
        return sum(sprites[taken[t]][0] if t in taken else 10 * len(t) for t in ts)

    atlas.put(elf, 4, sprites)
    assert len(parts) == 50
    for i, p in enumerate(parts):
        at = RECORDS + V + 40 * i
        r = list(struct.unpack_from("<20h", elf, at))
        w = width(p)
        if w > r[4] - 24:
            r[2], r[4] = 240 - (w + 24 + 1) // 2, (w + 25) // 2 * 2
        r[10] = (r[4] - 24 - w) // 2
        r[12:] = [taken[t] for t in p] + [NONE] * (8 - len(p))
        struct.pack_into("<20h", elf, at, *r)

    def ori(v, was, now):
        assert elf[v + V + 3] == 0x34 and struct.unpack_from("<H", elf, v + V)[0] == was, f"{v:06x}: not ori rN, zero, {was:#x}"
        struct.pack_into("<H", elf, v + V, now)

    for ids, xs, ls, added in EXTRA:
        for v, was, t in ids:
            ori(v, was, taken[t] if t else NONE)
        for v, was in xs:
            ori(v, was, 240 - max(map(width, ls)) // 2 - added)
    a = new.reshape(240, 256, 2)
    return unpics.swizzle(a[..., 0] | a[..., 1] << 4)


# The greys of the two 8bpp textures' palettes, read off the screen with the indexes painted into the texture: the palettes
# are not on the disc in plain form. Pinks and blues lie between them, so a ramp of indexes shows coloured specks.
def palette(outline, alphas, greys):
    """256 x RGBA: {index: alpha in %} of the outline's grey, {opaque index: grey}; every other index stays empty."""
    pal = np.zeros((256, 4), np.uint8)
    for i, a in alphas.items():
        pal[i] = (outline, outline, outline, round(a * 2.55))
    for i, g in greys.items():
        pal[i] = (g, g, g, 255)
    return pal


PAL_P2 = palette(57, {10: 3, 12: 6, 15: 8, 16: 10, 17: 12, 18: 16, 20: 20, 21: 23, 22: 26, 23: 29, 25: 36, 26: 40, 28: 42, 30: 47, 32: 52,
                       34: 57, 36: 61, 38: 66, 40: 71, 43: 78, 45: 80, 46: 88, 47: 90, 52: 98},
                  {53: 57, 58: 70, 103: 83, 108: 96, 113: 110, 119: 124, 127: 136, 132: 149, 139: 162, 146: 175, 153: 188, 161: 201,
                   167: 215, 173: 228, 178: 241, 182: 254})
GREYS = {106: 121, 107: 124, 108: 125, 111: 128, 112: 131, 113: 134, 114: 135, 115: 140, 117: 143, 118: 148, 120: 153, 124: 159, 127: 162,
         131: 166, 138: 171, 161: 180, 164: 183, 170: 187, 176: 192, 180: 195, 187: 199, 190: 203, 196: 208, 201: 212, 202: 215, 209: 219,
         220: 227, 222: 231, 226: 236, 233: 243, 237: 245, 246: 254, 255: 255}
PAL_P3 = palette(117, {68: 3, 69: 6, 70: 9, 71: 12, 73: 16, 75: 21, 77: 29, 80: 35, 82: 41, 85: 46, 87: 50, 88: 56, 90: 62, 91: 65, 93: 70,
                        95: 75, 98: 81, 103: 89, 100: 93}, {104: 116, **GREYS})
PAL_P4 = palette(76, {2: 5, 4: 10, 6: 13, 8: 19, 9: 21, 11: 24, 12: 27, 14: 32, 16: 39, 18: 44, 19: 48, 20: 55, 22: 63, 23: 69, 24: 72, 25: 78,
                       26: 90, 27: 96}, {28: 76, 29: 83, 30: 88, 46: 100, 48: 106, 63: 112, **GREYS})


def label(px, x, y, w, h, text, size, outline, pal, align="l", font="ui-bold.ttf"):
    """Empties a cell and letters it in white with the outline grey of a palette above."""
    edge = pal[pal[:, 3] == 255].min(0)
    t = gfx.text_layer((w, h), text, {"font": font, "size": size, "fill": (255, 255, 255, 255), "gap": 0, "squeeze": 0.7, "slant": 0,
                                      "outline": [(outline, tuple(edge))]}, align)
    px[y:y + h, x:x + w] = gfx.to_index(t, pal)


def prompts(b):
    """P2, the quick-save window: O OK, X Exit (256x128, 8bpp, at 0x10000)."""
    px = unswizzle(b[0x10000:], 256, 128).copy()
    label(px, 56, 0, 32, 20, "OK", 12, 1.6, PAL_P2)
    label(px, 104, 0, 32, 20, "Exit", 12, 1.6, PAL_P2)
    return unpics.swizzle(px)


def buttons(b):
    """P3, P4: the strip set at 0x19000."""
    size, = struct.unpack_from("<I", b, 0x19010)
    px = unpics.unswizzle(zlib.decompressobj(31).decompress(b[0x19020:0x1C000]), 256).copy()
    assert px.size == size
    for x, y, w, t in ((66, 16, 34, "Shoot"), (118, 16, 66, "Window"), (184, 16, 36, "On"), (220, 16, 36, "Off"), (102, 36, 34, "Exit"),
                       (154, 36, 60, "Skip"), (214, 36, 34, "Next")):
        label(px, x, y, w, 20, t, 12.5, 1.8, PAL_P3)
    line = np.zeros((16, 480), np.uint8)   # on the screen from edge to edge; the original keeps 4 px free
    label(line, 4, 0, 472, 16, "© 2011 Kenji Inoue / PUBLISHED BY ENTERBRAIN, INC. / Baka and Test 2 Production Committee   © Kenji Inoue / Kadokawa Shoten",
          9, 1, PAL_P4, align="c", font="ui.ttf")
    px[0:16] = line[:, :256]
    px[158:174] = 0
    px[158:174, :224] = line[:, 256:]
    strip = struct.pack("<I12x", size) + gfx.deflate(unpics.swizzle(px))
    strip = strip.ljust(-(-len(strip) // 16) * 16, b"\0")
    body = struct.pack("<3I", 1, 16, 16 + len(strip)).ljust(16, b"\0") + strip
    assert len(body) <= 0x3000 - 16, "pr.bin's button prompts outgrow their slot"
    return body.ljust(0x3000 - 16, b"\0")


def insert(b, elf):
    """pr.bin with the English pictures; elf (bytearray) gets the sprites, records and constants of the messages."""
    b = bytearray(b)
    b[0:0xF000] = messages(bytes(b), elf)
    b[0x10000:0x18000] = prompts(b)
    sealed = cpkx.seal(bytes(b[0x19000:0x1C000])) == bytes(b[0x19000:0x1C000])   # the set has a trailer of its own
    body = buttons(b) + bytes(16)
    b[0x19000:0x1C000] = cpkx.seal(body) if sealed else body
    return bytes(b)


if __name__ == "__main__":
    if sys.argv[1:2] != ["show"]:
        sys.exit(__doc__)
    elf = bytearray((gfx.ROOT / "work/eboot.elf").read_bytes())
    b = insert((gfx.ROOT / "work/pr.bin").read_bytes(), elf)
    a = unswizzle(b, 256, 240)
    p1 = np.stack([a & 15, a >> 4], 2).reshape(240, 512) * 17
    p2 = unswizzle(b[0x10000:], 256, 128)
    p3 = unpics.unswizzle(zlib.decompressobj(31).decompress(b[0x19020:0x1C000]), 256)
    page = np.zeros((240 + 192, 512), np.uint8)
    page[:240], page[240:368, :256], page[240:, 256:] = p1, p2, p3
    Image.fromarray(page).resize((1024, 864), 0).save(Path(sys.argv[2]))
