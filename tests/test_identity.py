"""Unpack and repack with no edits gives the original disc back; an edited entry lands in every copy of its file."""
import filecmp
import io
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import cpkx  # noqa: E402
import eboot  # noqa: E402
import pgd  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")


def test_identity(tmp_path):
    out = tmp_path / "same.iso"
    build.build(out)
    assert filecmp.cmp(out, build.ROM, shallow=False)


def test_edits():
    sc, un = (cpkx.entries(build.disc(build.DATA + n)[build.DATA + n]) for n in ("sc.cpk", "union.cpk"))
    grown = sc[1][:-16] + bytes(0x10000) + sc[1][-16:]   # past 0xFFFF: its row moves to the ITOC's second table
    pic = bytes([un[1103][0] ^ 1]) + un[1103][1:]
    new = build.pack({("sc.cpk", 1): grown, ("union.cpk", 1103): pic})
    cpk = new[build.DATA + "sc.cpk"]
    assert cpkx.entries(cpk) == {**sc, 1: cpkx.seal(grown)}
    # the game reads by the table in the EBOOT; ContentOffset of sc.cpk is 0x1000
    table = struct.unpack_from("<170H", eboot.decrypt(new[build.EBOOT]), eboot.SC_TABLE)
    for i, b in cpkx.entries(cpk).items():
        at, n = table[2 * i:2 * i + 2]
        assert cpk[0x1000 + at * 2048:0x1000 + (at + n) * 2048] == b
    union = new[build.DATA + "union.cpk"]
    assert cpkx.entries(union) == {**un, 1103: cpkx.seal(pic)}
    p = pgd.parse(new[build.DNS][:0x90])
    assert p.mac80_ok and pgd.decrypt(p, io.BytesIO(new[build.DNS]), 0, p.data_size) == union
    with pytest.raises(AssertionError, match="no such file"):
        build.pack({("sc.cpk", 999): b""})
