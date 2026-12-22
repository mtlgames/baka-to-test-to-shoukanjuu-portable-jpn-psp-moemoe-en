"""docs/re/script.md holds for every scenario file of the dump: the opcode walk stays in step with both offset tables."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import cpkx  # noqa: E402
import scdump  # noqa: E402

LBA, SIZE = 72080, 1163264   # /PSP_GAME/USRDIR/DATA/sc.cpk


def test_crypt_is_its_own_inverse():
    assert cpkx.crypt(b"@UTF")[:4] == bytes.fromhex("1f9ef3f5")
    assert cpkx.crypt(cpkx.crypt(bytes(range(256)))) == bytes(range(256))


@pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
def test_walk_hits_every_offset():
    with open(build.ROM, "rb") as f:
        f.seek(LBA * 2048)
        ents = cpkx.entries(f.read(SIZE))
    assert len(ents) == 85
    assert all(cpkx.seal(b) == b for b in ents.values())
    total = 0
    for n in range(84):
        a = scdump.words(ents[n])
        base, offs = scdump.table(ents[n])
        ops = {}
        for i, op, _, text in scdump.listing(a):
            ops[i * 2] = op
            assert "[" not in text, (n, text)   # no glyph number past the font
        assert base == total
        assert [k for k, op in ops.items() if op == 0xFFF0] == list(offs)
        assert all(ops[k] == 0xFFFC for k in scdump.entry_points(a))
        total += len(offs)
    assert total == 2755
