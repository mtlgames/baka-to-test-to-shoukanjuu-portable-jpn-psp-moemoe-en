"""Text drawn as pictures (docs/re/graphics.md): gfx/*.tsv -> gfx/out/ENTRY_SET.png, and those PNGs -> union.cpk entries.

    python -X utf8 tools/gfx.py draw [GROUP ...]          # gfx/GROUP.tsv (default: all) -> gfx/out/*.png, from the Japanese originals
    python -X utf8 tools/gfx.py look PIC OUT.png [ZOOM] [x,y,w,h]   # Japanese above English, for one picture
    python -X utf8 tools/gfx.py jp PIC OUT.png            # the original as an indexed PNG
    python -X utf8 tools/gfx.py runs PIC [GAP]            # where the ink is: rows, and in each the x ranges more than GAP apart
    python -X utf8 tools/gfx.py check                   # out/ is what the rows draw, every set fits its slot, no text too wide

Row: picture, rect x,y,w,h, English, style (STYLES), align (l c r, + t m b), sprites, cleared rects.
- picture: ENTRY_SET, as in work/pics; sprites: TABLE:NUMBER[=x,y,w,h] ..: that sprite now shows this row's rect (or the one given).
- The rect is emptied, then holds the English; "cleared rects" (x,y,w,h ..) are emptied too, before anything is drawn. English "" only
  empties. "Emptied" = palette index of BLANK for the picture. `\\n` breaks lines.
The PNGs are indexed with the game's own palette: hand-painted ones (no rows) work as well. The build reads only out/ and the sprites column."""
import functools
import io
import re
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import atlas
import cpkx
import unpics

ROOT = Path(__file__).resolve().parents[1]
GFX, OUT, FONTS = ROOT / "gfx", ROOT / "gfx/out", ROOT / "fonts"
PALETTE = {"1160_05": 6, "1160_06": 8}   # else the set's number
BPP4 = {"1160_07": 0x2400}   # 256 px wide, 4bpp: file offset of its 16 colours
SS = 4   # supersampling

# style: font file, size, fill (colour, or top..bottom gradient), outlines [(width, colour)] from the inside out, line gap,
# narrowest horizontal squeeze allowed, slant
WHITE, BROWN = (255, 255, 255, 255), (82, 56, 41, 255)
STYLES = {
    "ui": dict(font="ui-bold.ttf", size=14, fill=WHITE),
    "ui-brown": dict(font="ui-bold.ttf", size=14, fill=BROWN),
}


def style(name):
    import gfx_styles   # one line per style, kept apart so that groups can add theirs
    return {"gap": 0, "squeeze": 0.75, "slant": 0, "outline": [], **(STYLES | gfx_styles.STYLES)[name]}


@functools.cache
def entry(n):
    f = ROOT / f"work/un/{n:04d}.bin"
    if not f.is_file():   # a fresh clone
        import build
        f.parent.mkdir(parents=True, exist_ok=True)
        for i, b in cpkx.entries(build.disc(build.DATA + "union.cpk")[build.DATA + "union.cpk"]).items():
            (f.parent / f"{i:04d}.bin").write_bytes(b)
    return f.read_bytes()


@functools.cache
def original(pic):
    """(index array, palette 256x4, file offset of the set, raw strip sizes)"""
    n, s = map(int, pic.split("_"))
    b = entry(n)
    at, strips = unpics.sets(b)[s]
    pals = unpics.sets(b)[0][0] // 1024
    pal = PALETTE.get(pic, min(s, max(pals - 1, 0)))
    w, linear = unpics.guess_layout(b, strips, pal)
    raw = b"".join(strips)
    if pic in BPP4:
        a = unpics.unswizzle(raw, 128)
        colours = np.frombuffer(b[BPP4[pic]:BPP4[pic] + 64], np.uint8).reshape(16, 4)
        return np.stack([a & 15, a >> 4], 2).reshape(len(a), -1), np.tile(colours, (16, 1)), at, [len(x) for x in strips]
    assert not linear
    return unpics.unswizzle(raw, w), unpics.palette(b, pal), at, [len(x) for x in strips]


def pixels(pic, idx):
    """The raw bytes of a set from its index array."""
    return unpics.swizzle(idx[:, ::2] | idx[:, 1::2] << 4 if pic in BPP4 else idx)


@functools.lru_cache(64)
def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def text_layer(size, text, st, align):
    """RGBA float picture (premultiplied 0-1) of the text in a box. Exits if it can't fit."""
    w, h = size
    f = font(st["font"], round(st["size"] * SS))
    ls = text.split("\\n")
    out = max([o for o, _ in st["outline"]], default=0)
    asc, desc = f.getbbox("H")[1], f.getbbox("Hg")[3]
    line = f.getbbox("H")[3] - asc   # cap height
    pitch = line + round((st["size"] * 0.42 + st["gap"]) * SS)
    tall = line + pitch * (len(ls) - 1) + (desc - f.getbbox("H")[3] if len(ls) > 1 or re.search("[gjpqy,;Q]", ls[-1]) else 0)
    slant = st["slant"] * line
    wide = max(f.getlength(t) for t in ls) + slant
    room = (w - 2 * out) * SS
    scale = min(1, room / wide)
    if scale < st["squeeze"]:
        sys.exit(f"{text!r}: {wide / SS + 2 * out:.0f} px, squeezed {wide * st['squeeze'] / SS + 2 * out:.0f}, the box has {w}")
    if tall > (h - 2 * out) * SS + SS:
        sys.exit(f"{text!r}: {tall / SS + 2 * out:.0f} px tall, the box has {h}")
    m = Image.new("L", (int(wide) + 8 * SS, h * SS), 0)
    caps = line + pitch * (len(ls) - 1)   # centred on the capitals, so that labels side by side share a baseline
    y0 = {"t": out * SS, "b": h * SS - tall - out * SS}.get(align[1:2], (h * SS - caps) / 2)
    y0 = max(0, min(round(y0 / SS), (h * SS - tall) // SS)) * SS
    d = ImageDraw.Draw(m)
    widest = max(f.getlength(t) for t in ls)
    for i, t in enumerate(ls):
        x = {"l": 0, "c": (widest - f.getlength(t)) / 2, "r": widest - f.getlength(t)}[align[0]]
        d.text((x, y0 + i * pitch - asc), t, font=f, fill=255)
    if slant:
        k = st["slant"]
        m = m.transform(m.size, Image.AFFINE, (1, k, -k * (y0 + line), 0, 1, 0), Image.BICUBIC)
    m = m.resize((max(1, round(m.width * scale)), m.height), Image.LANCZOS)
    mask = Image.new("L", (w * SS, h * SS), 0)
    real = wide * scale
    left = {"l": out * SS, "c": (w * SS - real) / 2, "r": w * SS - out * SS - real}[align[0]]
    mask.paste(m, (round(left / SS) * SS, 0))
    a = np.asarray(mask, float) / 255

    def small(x):
        return x.reshape(h, SS, w, SS).mean((1, 3))

    res = np.zeros((h, w, 4))
    for width_, colour in sorted(st["outline"], key=lambda o: -o[0]):
        res = over(res, small(grow(a, width_ * SS)), colour)
    fill = st["fill"]
    if isinstance(fill, list):
        top, bot = y0 / SS, (y0 + tall) / SS
        k = np.clip((np.arange(h) - top) / max(bot - top - 1, 1), 0, 1)
        stops = np.linspace(0, 1, len(fill))
        fill = np.stack([np.interp(k, stops, [c[i] for c in fill]) for i in range(4)], 1)[:, None, :]
    return over(res, small(a), fill)


def grow(a, r):
    from PIL import ImageFilter
    from scipy.ndimage import distance_transform_edt
    return np.clip(r + 0.5 - distance_transform_edt(a < 0.5), 0, 1)


def over(base, cover, colour):
    c = np.asarray(colour, float) / 255
    alpha = cover[..., None] * c[..., 3:]
    return np.concatenate([c[..., :3] * alpha + base[..., :3] * (1 - alpha), alpha + base[..., 3:] * (1 - alpha)], 2)


def premultiplied(pal):
    p = pal.astype(float) / 255
    return np.concatenate([p[:, :3] * p[:, 3:], p[:, 3:]], 1)


def to_index(rgba, pal):
    """Nearest palette entry for premultiplied RGBA."""
    p = premultiplied(pal)
    flat = rgba.reshape(-1, 4)
    out = np.empty(len(flat), np.uint8)
    for i in range(0, len(flat), 8192):
        out[i:i + 8192] = ((flat[i:i + 8192, None] - p[None]) ** 2 * [1, 1, 1, 1.5]).sum(2).argmin(1)
    return out.reshape(rgba.shape[:2])


def rows(groups=None):
    for f in sorted(GFX.glob("*.tsv")):
        if groups and f.stem not in groups:
            continue
        for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if line and not line.startswith("#"):
                c = (line.split("\t") + [""] * 7)[:7]
                yield dict(zip(("pic", "rect", "en", "style", "align", "sprites", "clear"), c), at=f"{f.name}:{i}", group=f.stem)


def rect(s):
    return tuple(map(int, s.split(",")))


def blank_index(idx, pal, x, y, w, h):
    """The index that fills an emptied rect: the fully transparent entry the picture uses most, else the rect's commonest one."""
    clear = [i for i in range(256) if pal[i][3] == 0]
    n = np.bincount(idx.ravel(), minlength=256)
    if clear and n[clear].max():
        return max(clear, key=lambda i: n[i])
    return int(np.bincount(idx[y:y + h, x:x + w].ravel()).argmax())


def draw(groups=None):
    """{picture: index array} for the pictures with rows."""
    todo, done = {}, {}
    for r in rows(groups):
        todo.setdefault(r["pic"], []).append(r)
    for pic, rs in todo.items():
        idx, pal = original(pic)[0].copy(), original(pic)[1]
        src = idx.copy()
        for r in rs:
            for x, y, w, h in [rect(c) for c in ([r["rect"]] if r["rect"] else []) + r["clear"].split()]:
                assert x + w <= idx.shape[1] and y + h <= idx.shape[0], f"{r['at']}: rect outside the picture"
                idx[y:y + h, x:x + w] = blank_index(src, pal, x, y, w, h)
        for r in rs:
            if not r["en"]:
                continue
            x, y, w, h = rect(r["rect"])
            try:
                t = text_layer((w, h), r["en"], style(r["style"]), r["align"] or "c")
            except SystemExit as e:
                sys.exit(f"{r['at']}: {e}")
            under = premultiplied(pal)[idx[y:y + h, x:x + w]]
            new = to_index(t + under * (1 - t[..., 3:]), pal)
            idx[y:y + h, x:x + w] = np.where(t[..., 3] > 0.02, new, idx[y:y + h, x:x + w])
        done[pic] = idx
    return done


def save(idx, pal, path):
    im = Image.new("P", idx.shape[::-1])
    im.frombytes(idx.tobytes())
    im.putpalette(pal[:, :3].tobytes())
    im.save(path, transparency=bytes(pal[:, 3]), optimize=False)


def show(idx, pal):
    im = Image.new("RGBA", idx.shape[::-1], (96, 96, 128, 255))
    im.alpha_composite(Image.fromarray(pal[idx]))
    return im.convert("RGB")


def deflate(data):
    """The smallest gzip member, with the header bytes of the originals (no time, XFL 4, OS 3)."""
    best = min((zlib.compress(data, 9, -15) if False else _raw(data, m, s) for m in (8, 9) for s in (0, 1)), key=len)
    return b"\x1f\x8b\x08\0\0\0\0\0\x04\x03" + best + struct.pack("<2I", zlib.crc32(data), len(data))


def _raw(data, mem, strategy):
    c = zlib.compressobj(9, zlib.DEFLATED, -15, mem, strategy)
    return c.compress(data) + c.flush()


def put_set(b, pic, idx):
    """Entry bytes b with the set's pixels replaced. The set keeps its offset (the EBOOT has them) and is sealed again."""
    n, s = map(int, pic.split("_"))
    _, _, at, sizes = original(pic)
    raw, strips, k = pixels(pic, idx), [], 0
    assert len(raw) == sum(sizes), pic
    for size in sizes:
        strip = struct.pack("<I12x", size) + deflate(raw[k:k + size])
        strips.append(strip.ljust(-(-len(strip) // 16) * 16, b"\0"))   # the game reads the size as a word: unaligned = crash at boot
        k += size
    head = 16 * -(-(4 * (len(strips) + 2)) // 16)
    offs = [head]
    for x in strips:
        offs.append(offs[-1] + len(x))
    body = struct.pack(f"<{len(offs) + 1}I", len(strips), *offs).ljust(head, b"\0") + b"".join(strips)
    all_ = [h for h, _ in unpics.sets(entry(n))]
    end = all_[s + 1] if s + 1 < len(all_) else len(b)
    room = end - at - 16
    if len(body) > room:
        raise ValueError(f"{pic}: {len(body)} bytes, its slot has {room}")
    slot = cpkx.seal(body.ljust(room, b"\0") + bytes(16)) if len(all_) > 1 else body.ljust(room, b"\0") + bytes(16)
    return b[:at] + slot + b[end:]


def edits(elf):
    """{("union.cpk", entry): bytes} from gfx/out, and the new sprite rects written into the bytearray elf."""
    out = {}
    for f in sorted(OUT.glob("*.png")):
        n = int(f.stem.split("_")[0])
        key = "union.cpk", n
        out[key] = put_set(out.get(key, entry(n)), f.stem, np.array(Image.open(f)))
    for r in rows():
        for s in r["sprites"].split():
            which, _, own = s.partition("=")
            table, number = map(int, which.split(":"))
            x, y, w, h = rect(own or r["rect"])
            atlas.put(elf, table, {number: (w, h, w, h, x, y)})
    return out


def main(argv):
    if argv[:1] == ["draw"]:
        OUT.mkdir(parents=True, exist_ok=True)
        for pic, idx in draw(argv[1:]).items():
            save(idx, original(pic)[1], OUT / f"{pic}.png")
            put_set(entry(int(pic.split("_")[0])), pic, idx)
            print(pic)
    elif argv[:1] == ["jp"]:
        idx, pal, _, _ = original(argv[1])
        save(idx, pal, argv[2])
    elif argv[:1] == ["look"]:
        idx, pal, _, _ = original(argv[1])
        ims = [show(idx, pal), show(np.array(Image.open(OUT / f"{argv[1]}.png")), pal)]
        zoom = int((argv + ["1"])[3])if len(argv) > 3 else 1
        if len(argv) > 4:
            x, y, w, h = rect(argv[4])
            ims = [i.crop((x, y, x + w, y + h)) for i in ims]
        ims = [i.resize((i.width * zoom, i.height * zoom), Image.NEAREST) for i in ims]
        side = ims[0].height > ims[0].width
        page = Image.new("RGB", (ims[0].width * (1 + side) + 4, ims[0].height * (2 - side) + 4), (255, 0, 255))
        page.paste(ims[0], (0, 0))
        page.paste(ims[1], (ims[0].width + 4, 0) if side else (0, ims[0].height + 4))
        page.save(argv[2])
    elif argv[:1] == ["runs"]:
        idx, pal, _, _ = original(argv[1])
        gap = int((argv + ["5"])[2]) if len(argv) > 2 else 5
        ink = pal[idx][..., 3] > 0

        def runs(line, gap):
            at = np.flatnonzero(line)
            cut = np.flatnonzero(np.diff(at) > gap) if len(at) else []
            return [(int(at[a]), int(at[b]) + 1) for a, b in zip([0, *(cut + 1)], [*cut, len(at) - 1])] if len(at) else []

        for y0, y1 in runs(ink.any(1), 1):
            print(f"y {y0}-{y1}:", " ".join(f"{a}-{b}" for a, b in runs(ink[y0:y1].any(0), gap)))
    elif argv == ["check"]:
        bad = [p for p, idx in draw().items() if not (OUT / f"{p}.png").exists() or (np.array(Image.open(OUT / f"{p}.png")) != idx).any()]
        if bad:
            sys.exit(f"gfx/out is not what gfx/*.tsv draws (run gfx.py draw): {bad}")
        edits(bytearray((ROOT / "work/eboot.elf").read_bytes()))
        print(len(list(OUT.glob("*.png"))), "pictures ok")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
