"""English glyphs for the game's two text fonts, as PNG sheets in fonts/ (committed, edit them by hand if a letter needs it).

    python -X utf8 tools/enfont.py make        # render fonts/en18.png and en14.png from the TTFs in work/fonts (overwrites)
    python -X utf8 tools/enfont.py text "Some text" OUT.png     # preview a line in both sizes, 3x

Sheet: cells of CELL[size] in the order of CHARS, 16 per row; grey 0/85/170/255 = pixel values 0-3. The top row of a cell is
a ruler, not part of the glyph: its white pixels are the advance.
The build reads only the sheets: insert(font bytes, size) puts them over the full-width cells of the same characters."""
import functools
import sys
from pathlib import Path

from jpfont import CHARS as JP

ROOT = Path(__file__).resolve().parents[1]
# size -> TTF, point size, baseline row, bytes per row, bytes per cell, offset in the file, darkening gamma
FONTS = {18: ("MPLUSRounded1c-Medium.ttf", 15.5, 14, 5, 92, 0, 0.75),
         14: ("MPLUSRounded1c-Bold.ttf", 12, 11, 4, 56, 0x32000, 0.8)}
CELL = {18: 20, 14: 14}   # widest glyph a cell holds
KERN_J = {18: 3, 14: 2}   # the hook of a j goes that far under the letter before it: draw() in vwf.c
ASCII = "".join(map(chr, range(0x20, 0x7F)))
# ASCII character -> the character whose cell it takes (JIS X 0208 has all but the straight double quote as a full-width form)
SPECIAL = {" ": "\u3000", "'": "’", '"': "”", "-": "−", "~": "〜", "\\": "＼", "`": "‘", "$": "＄", "|": "｜"}
EXTRA = "“…—×♪♥★☆éō→←↑↓○△□"   # drawn in their own cells when JIS has them
CHARS = [c for c in ASCII + EXTRA if c not in "éō♥"]


def code(c):
    """Glyph number of an English character."""
    j = SPECIAL.get(c) or (chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else {"—": "―"}.get(c, c))
    return JP.index(j)


@functools.cache
def sheet(size):
    """{character: (advance, rows of pixel values)}"""
    from PIL import Image
    w, im = CELL[size], Image.open(ROOT / f"fonts/en{size}.png").convert("L")
    out = {}
    for i, c in enumerate(CHARS):
        x, y = i % 16 * w, i // 16 * (size + 1)
        px = [[im.getpixel((x + dx, y + dy)) for dx in range(w)] for dy in range(size + 1)]
        out[c] = sum(v > 127 for v in px[0]), [[v // 85 for v in r] for r in px[1:]]
    return out


def insert(b, size):
    """The font file with the English cells; the advance goes to the spare bits the VWF code reads (docs/re/text-engine.md)."""
    _, _, _, rb, cell, base, _ = FONTS[size]
    b = bytearray(b)
    cells = {code(c): g for c, g in sheet(size).items()}
    if size == 14:   # the exam window writes "5000点 → 3100点" with its own glyph numbers (0x3BD04)
        (p, left), (t, right) = (sheet(size)[c] for c in "pt")
        cells[JP.index("点")] = p + t, [a[:p] + b[:size - p] for a, b in zip(left, right)]
    for c, (adv, rows) in cells.items():
        at = base + c * cell
        assert 0 < adv <= size, c
        for y, r in enumerate(rows):
            assert not any(r[18 if size == 18 else 14:]), f"{c}: ink outside the cell"
            b[at + y * rb:at + (y + 1) * rb] = sum(v << 2 * x for x, v in enumerate(r)).to_bytes(rb, "little")
        if size == 18:
            b[at + 90] = adv
        else:
            b[at + 3] |= adv << 4
    return bytes(b)


@functools.cache   # called per line of text
def widths(size):
    return {c: a for c, (a, _) in sheet(size).items()}


def make():
    from PIL import Image, ImageChops, ImageDraw, ImageFont
    (ROOT / "fonts").mkdir(exist_ok=True)
    for size, (ttf, pt, base, *_, gamma) in FONTS.items():
        f = ImageFont.truetype(str(ROOT / "work/fonts" / ttf), pt, layout_engine=ImageFont.Layout.BASIC)
        w = CELL[size]
        im = Image.new("L", (16 * w, -(-len(CHARS) // 16) * (size + 1)))
        for i, c in enumerate(CHARS):
            g = Image.new("L", (64, 64))
            ImageDraw.Draw(g).text((16, base), c, 255, f, anchor="ls")
            if c == "…":   # the font's is the Japanese one, at mid height: put it on the baseline
                g = ImageChops.offset(g, 0, base - g.getbbox()[3])
            x0, _, x1, _ = g.getbbox() or (16, 0, 16, 0)
            # side bearings are cut to a fixed 1 px gap: the font's own fractions of a pixel would round unevenly.
            # A faint last column counts as gap ("fox" fell apart)
            faint = x1 > x0 and max(g.crop((x1 - 1, 0, x1, 64)).tobytes()) / 255 < (1.5 / 3) ** (1 / gamma)
            adv = min(x1 - x0 + (not faint), size) if c != " " else round(size * 0.26)
            x, y = i % 16 * w, i // 16 * (size + 1)
            for dx in range(adv):
                im.putpixel((x + dx, y), 255)
            for dy in range(size):
                for dx in range(min(x1 - x0, w)):
                    v = g.getpixel((x0 + dx, dy)) / 255
                    im.putpixel((x + dx, y + 1 + dy), round(v ** gamma * 3) * 85)
        im.save(ROOT / f"fonts/en{size}.png")
        print(size, im.size)


def preview(text, out):
    from PIL import Image
    im = Image.new("L", (400, 40))
    for size, top in ((18, 0), (14, 22)):
        s, x = sheet(size), 2
        for c in text:
            adv, rows = s[c]
            for y, r in enumerate(rows):
                for dx, v in enumerate(r):
                    if v and x + dx < 400:
                        im.putpixel((x + dx, top + y), v * 85)
            x += adv
        print(size, x - 2, "px,", round((x - 2) / len(text), 2), "per character")
    im.resize((1200, 120), Image.NEAREST).save(out)


if __name__ == "__main__":
    if sys.argv[1:] == ["make"]:
        make()
    elif sys.argv[1:2] == ["text"] and len(sys.argv) == 4:
        preview(*sys.argv[2:])
    else:
        sys.exit(__doc__)
