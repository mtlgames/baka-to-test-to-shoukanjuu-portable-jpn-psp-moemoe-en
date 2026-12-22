"""Render the pictures of union.cpk entries 1000-1189 (survey only). Format: docs/re/graphics.md.

    python -X utf8 tools/unpics.py OUTDIR ID [ID ...]    # needs work/un/NNNN.bin (cpkx.py extract)

Writes ID_SS.png per strip set SS, with the palette of the same number; width and swizzling are guessed (guess_layout)."""
import argparse
import struct
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def sets(b):
    """[(header offset, [strip bytes])]: header = u32 count, u32 first strip offset, u32 following offsets (relative to
    the header; the last one is the end); a strip = u32 raw size, 12 zero bytes, one gzip member."""
    out, k = [], 0
    while (k := b.find(b"\x1f\x8b\x08", k)) >= 0:
        first = k - 16
        for hdr in range(16, 0x100, 16):   # the header sits right before its first strip
            h = first - hdr
            if h < 0:
                break
            n, off = struct.unpack_from("<2I", b, h)
            if off == hdr and 0 < n <= hdr // 4 - 2:
                break
        else:
            h = -1
        if h < 0:
            k += 3
            continue
        offs = struct.unpack_from(f"<{n + 1}I", b, h + 4)
        strips = [zlib.decompressobj(31).decompress(b[h + o + 16:h + e]) for o, e in zip(offs, offs[1:])]
        for o, s in zip(offs, strips):
            assert struct.unpack_from("<I", b, h + o)[0] == len(s)
        out.append((h, strips))
        k = h + offs[-1]
    return out


def unswizzle(raw, wb):
    h = len(raw) // (wb * 8) * 8
    a = np.frombuffer(raw[:wb * h], np.uint8)
    return a.reshape(h // 8, wb // 16, 8, 16).transpose(0, 2, 1, 3).reshape(h, wb)


def swizzle(a):
    h, wb = a.shape
    return a.reshape(h // 8, 8, wb // 16, 16).transpose(0, 2, 1, 3).tobytes()


def palette(b, n=0):
    return np.frombuffer(b[n * 1024:n * 1024 + 1024], np.uint8).reshape(256, 4)


def picture(b, strips, pal=0, width=512, bpp4=False, linear=False):
    raw = b"".join(strips)
    wb = width // 2 if bpp4 else width
    a = np.frombuffer(raw[:len(raw) // wb * wb], np.uint8).reshape(-1, wb) if linear else unswizzle(raw, wb)
    if bpp4:
        a = np.stack([a & 15, a >> 4], 2).reshape(a.shape[0], -1)
        return Image.fromarray((a * 17).astype(np.uint8))
    t = Image.fromarray(palette(b, pal)[a])
    im = Image.new("RGBA", t.size, (96, 96, 128, 255))
    im.alpha_composite(t)
    return im.convert("RGB")


def guess_layout(b, strips, pal):
    """(width, linear) whose neighbouring pixels differ least: the files don't store the texture width."""
    raw, p, best = b"".join(strips), palette(b, pal).astype(int), []
    if len(raw) == 512 * 272 or len(raw) % 512:   # full screens; 1179-1187 (chibi animations, no text) stay unsolved
        return 512, len(raw) % 512 != 0
    for linear in (False, True):
        for w in (64, 128, 256, 512):
            if len(raw) % (w * 8):
                continue
            a = np.frombuffer(raw, np.uint8).reshape(-1, w) if linear else unswizzle(raw, w)
            c = p[a]
            best.append((np.abs(c[1:] - c[:-1]).mean() + np.abs(c[:, 1:] - c[:, :-1]).mean(), w, linear))
    return min(best)[1:]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out")
    ap.add_argument("ids", type=int, nargs="+")
    a = ap.parse_args()
    Path(a.out).mkdir(parents=True, exist_ok=True)
    for i in a.ids:
        b = (ROOT / f"work/un/{i:04d}.bin").read_bytes()
        ss, got = sets(b), []
        npal = ss[0][0] // 1024 if ss else 0
        for s, (h, strips) in enumerate(ss):
            pal = min(s, max(npal - 1, 0))
            w, linear = guess_layout(b, strips, pal)
            got.append(f"{w}{'L' if linear else ''}")
            picture(b, strips, pal, w, False, linear).save(f"{a.out}/{i}_{s:02d}.png")
        print(i, "palettes", npal, "sets", len(ss), " ".join(got))
