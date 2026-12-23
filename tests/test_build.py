"""The English build changes what it means to change and nothing else, file by file on the disc."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import atlas  # noqa: E402
import build  # noqa: E402
import cpkx  # noqa: E402
import eboot  # noqa: E402
import enfont  # noqa: E402
import engine  # noqa: E402
import english  # noqa: E402
import gametext as gt  # noqa: E402
import gfx  # noqa: E402
import gfx_movies  # noqa: E402
import gfx_xmb  # noqa: E402
import iso9660  # noqa: E402
import sysmsg  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")


@pytest.fixture(scope="module")
def isos(tmp_path_factory):
    out = tmp_path_factory.mktemp("en") / "en.iso"
    build.build(out, english.edits() | gfx_movies.edits())
    with open(build.ROM, "rb") as a, open(out, "rb") as b:
        yield (a, iso9660.listing(a)), (b, iso9660.listing(b))


def read(iso, path):
    f, files = iso
    lba, size = next((lba, size) for p, lba, size, _ in files if p == path)
    f.seek(lba * 2048)
    return f.read(size)


def test_files(isos):
    old, new = isos
    names = [p for p, *_ in old[1]]
    assert names == [p for p, *_ in new[1]]
    changed = {p for p in names if read(old, p) != read(new, p)}
    movies = {f"{build.DATA}{n}.pmf" for n in gfx_movies.INPUTS}
    icons = {f + n for f in gfx_xmb.FOLDERS for n in ("ICON0.PNG", "PIC1.PNG")}
    data = {build.DATA + n for n in ("sc.cpk", "union.cpk", "lt.bin", "pr.bin")}
    assert changed == movies | icons | data | {build.DNS, build.EBOOT, gt.SFO}
    for p in movies | icons:   # rewritten in place
        assert len(read(old, p)) == len(read(new, p)), p


def test_pictures(isos):
    old, new = (cpkx.entries(read(i, build.DATA + "union.cpk")) for i in isos)
    assert {n for n in old if old[n] != new[n]} == {int(f.stem[:4]) for f in gfx.OUT.glob("*.png")} | {1154}


def test_program(isos):
    """Outside the hooks (tools/engine.py, tests/test_engine.py) only sprite tables, system messages, text positions and the
    position table of the scenario files change."""
    old = eboot.decrypt(read(isos[0], build.EBOOT))
    new, hooked = eboot.decrypt(read(isos[1], build.EBOOT)), engine.patch(old)
    assert len(new) == len(hooked)
    fine = bytearray(len(new))

    def allow(at, n):
        fine[at:at + n] = b"\1" * n
    for _, size, pos, count in atlas.tables(old):
        if count < 1000:
            allow(size + atlas.V, 8 * count)
            allow(pos + atlas.V, 4 * count)
    for v in gt.SYSTEM:
        allow(v + gt.V, max(e["max"] for e in english.load()["system.json"] if e["id"] == f"sys_{v:06X}") + 1)
    for _, sites, _ in english.CENTRE:
        for v in sites:
            allow(v + gt.V, 2)
    allow(eboot.SC_TABLE, struct.calcsize("<170H"))
    placed, pr = bytearray(hooked), build.DATA + "pr.bin"   # system messages: insert() checks each instruction it changes
    sysmsg.insert(enfont.insert(read(isos[0], pr), 14), placed)
    for i, (a, b) in enumerate(zip(hooked, placed)):
        if a != b:
            fine[i] = 1
    stray = [hex(i) for i in range(len(new)) if hooked[i] != new[i] and not fine[i]]
    assert not stray, stray[:20]
