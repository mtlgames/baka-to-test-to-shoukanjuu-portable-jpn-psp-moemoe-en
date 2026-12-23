"""Redrawn pictures go into their entries whole, and where the game can read them."""
import re
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import gfx  # noqa: E402
import gfx_movies  # noqa: E402
import gfx_xmb  # noqa: E402
import sysmsg  # noqa: E402
import unpics  # noqa: E402


KEPT = {"1099_00"}   # publisher logo


def test_every_survey_row_is_drawn():
    """docs/re/graphics.md lists every picture with Japanese in it: each one has an English file, or stands in KEPT."""
    survey = (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8")
    want, other = set(), set()
    for ids, where in re.findall(r"^\| ([A-Z]?\d+(?:, \d+)*) \| (.*?) \|", survey, re.M):
        if not ids[0].isdigit():
            other.add(ids)
            continue
        sets = set()
        for a, b in re.findall(r"(\d+)(?:-(\d+))?", where):
            sets |= set(range(int(a), int(b or a) + 1))
        want |= {f"{n}_{s:02d}" for n in ids.split(", ") for s in sets}
    assert len(want) > 40
    assert want - {f.stem for f in gfx.OUT.glob("*.png")} == KEPT
    # P: tools/sysmsg.py, X1: tools/gfx_xmb.py, M: tools/gfx_movies.py
    assert other == {"P1", "P2", "P3", "P4", "X1", "M1", "M2", "M3"}
    for f in ("ICON0.PNG", "PIC1.PNG"):
        path = f"/PSP_GAME/{f}"
        assert (gfx_xmb.OUT / f).read_bytes() != build.disc(path)[path], f
    for name in gfx_movies.INPUTS:
        assert f"`{name}.pmf`" in survey and gfx_movies.movie(name) != gfx_movies.original(name).read_bytes(), name


def test_prompts_keep_to_the_greys_of_the_originals():
    """P2-P4 in pr.bin: their palettes have pinks and blues between the greys, so English uses only what the Japanese used there."""
    path = build.DATA + "pr.bin"
    old = build.disc(path)[path]

    def p2(b):
        return unpics.unswizzle(b[:0x8000], 256)[0:20, 56:136]

    def p34(b):   # the (c) line, the prompts, the line's second half
        px = unpics.unswizzle(zlib.decompressobj(31).decompress(b[0x20:]), 256)
        return np.concatenate([px[0:16], px[16:56], px[158:174]])
    for before, after in ((p2(old[0x10000:]), p2(sysmsg.prompts(old))), (p34(old[0x19000:]), p34(sysmsg.buttons(old)))):
        assert (before != after).any() and set(np.unique(after)) <= set(np.unique(before))


def test_ending_copyright_lines_stay_english():
    """The original lines (y 228-264, still from frame 1320) are gone in every frame, up to the end of their fade-out."""
    gfx_movies.movie("ed")
    old, new = (gfx_movies.decode(f)[1320:1504, 228:264].max(3).astype(int) for f in (gfx_movies.original("ed"), gfx_movies.WORK / "en/ed.pmf"))
    core = old[100] > 200   # frame 1420
    for t, (a, b) in enumerate(zip(old, new), 1320):
        ink, left = a[core].mean() - 46, np.abs(a - b)[core].mean()   # 46: the picture behind the letters
        assert left > ink * 0.3, f"frame {t}: the Japanese lines show ({left:.1f} of {ink:.1f} changed)"


def test_pictures_go_in():
    pngs = sorted(gfx.OUT.glob("*.png"))
    assert pngs
    for f in pngs:
        n, s = map(int, f.stem.split("_"))
        idx = np.array(Image.open(f))
        b = gfx.put_set(gfx.entry(n), f.stem, idx)
        assert len(b) == len(gfx.entry(n)), f.stem
        at, strips = unpics.sets(b)[s]
        count = struct.unpack_from("<I", b, at)[0]
        offsets = struct.unpack_from(f"<{count + 1}I", b, at + 4)
        assert not any((at + o) % 16 for o in offsets), f"{f.stem}: unaligned strip, the game crashes at boot"
        assert b"".join(strips) == gfx.pixels(f.stem, idx), f.stem
