"""Redrawn pictures go into their entries whole, and where the game can read them."""
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gfx  # noqa: E402
import unpics  # noqa: E402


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
        assert b"".join(strips) == unpics.swizzle(idx), f.stem
