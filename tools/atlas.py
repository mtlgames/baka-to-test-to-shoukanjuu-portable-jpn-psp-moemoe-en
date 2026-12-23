"""The game's sprite tables: which rectangle of which texture a sprite number shows (docs/re/graphics.md).

    python -X utf8 tools/atlas.py list                   # every table: address, sprites, texture extent
    python -X utf8 tools/atlas.py show N PICTURE.png OUT.png [ZOOM]   # its sprites cut out of a texture, with their numbers

Library: tables(elf), sprites(elf, n) -> [(w, h, shown w, shown h, u, v)], put(elf, n, {sprite: rect}). Needs work/eboot.elf."""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V = 0xC0            # file offset - vaddr
TABLES = 0x136920   # 16 bytes per table: texture struct, sizes (4 u16 each), positions (2 u16 each), sprite count
COUNT = 113


def tables(e):
    return [struct.unpack_from("<4I", e, TABLES + V + 16 * i) for i in range(COUNT)]


def sprites(e, n):
    _, size, pos, count = tables(e)[n]
    return [struct.unpack_from("<4H", e, size + V + 8 * k) + struct.unpack_from("<2H", e, pos + V + 4 * k) for k in range(count)]


def put(e, n, rects):
    """Write new (w, h, shown w, shown h, u, v) into the bytearray e."""
    _, size, pos, count = tables(e)[n]
    for k, r in rects.items():
        assert k < count
        struct.pack_into("<4H", e, size + V + 8 * k, *r[:4])
        struct.pack_into("<2H", e, pos + V + 4 * k, *r[4:])


if __name__ == "__main__":
    elf = (ROOT / "work/eboot.elf").read_bytes()
    if sys.argv[1:2] == ["list"]:
        for i, t in enumerate(tables(elf)):
            s = sprites(elf, i) if t[3] < 1000 else []
            print(i, *(f"{x:x}" for x in t[:3]), t[3], max((r[4] + r[0] for r in s), default=0), max((r[5] + r[1] for r in s), default=0))
    elif sys.argv[1:2] == ["show"]:
        from PIL import Image, ImageDraw
        n, im, zoom = int(sys.argv[2]), Image.open(sys.argv[3]).convert("RGB"), int((sys.argv + ["2"])[5])
        page = Image.new("RGB", (1000, 1600), (40, 90, 40))
        d, x, y, row = ImageDraw.Draw(page), 0, 0, 0
        for k, (w, h, _, _, u, v) in enumerate(sprites(elf, n)):
            if not w or not h:
                continue
            c = im.crop((u, v, u + w, v + h)).resize((w * zoom, h * zoom), Image.NEAREST)
            if x + max(c.width, 20) > page.width:
                x, y, row = 0, y + row + 13, 0
            d.text((x, y), str(k), fill=(255, 255, 0))
            page.paste(c, (x, y + 11))
            x, row = x + max(c.width, 20) + 4, max(row, c.height)
        page.crop((0, 0, page.width, min(page.height, y + row + 13))).save(sys.argv[4])
    else:
        sys.exit(__doc__)
