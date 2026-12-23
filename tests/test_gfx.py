"""Redrawn pictures go into their entries whole, and where the game can read them."""
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import gfx  # noqa: E402
import gfx_movies  # noqa: E402
import gfx_xmb  # noqa: E402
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
