"""Pack pictures into 1:1 labelled sheets for the graphics survey.

    python -X utf8 tools/montage.py OUTPREFIX COLWIDTH COLS MAXHEIGHT PNG [PNG ...]    # writes OUTPREFIX_1.png ..."""
import sys

from PIL import Image, ImageDraw

if __name__ == "__main__":
    prefix, cw, cols, maxh = sys.argv[1], *map(int, sys.argv[2:5])
    page, x, y, n = None, 0, 0, 0

    def flush():
        global n
        if page:
            n += 1
            page.save(f"{prefix}_{n}.png")

    for f in sys.argv[5:]:
        im = Image.open(f).convert("RGB")
        if im.width > cw:
            im = im.resize((cw, im.height * cw // im.width), Image.LANCZOS)
        if page and y + im.height + 12 > maxh and y:
            x, y = x + 1, 0
        if page is None or x >= cols:
            flush()
            page, x, y = Image.new("RGB", (cw * cols + 4 * cols, maxh)), 0, 0
        ImageDraw.Draw(page).text((x * (cw + 4), y), f.replace("\\", "/").rsplit("/", 1)[-1], fill=(255, 255, 0))
        page.paste(im, (x * (cw + 4), y + 11))
        y += im.height + 13
    flush()
    print(n, "sheets")
