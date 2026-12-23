"""Build build/bakatest_en.iso from the clean dump. Refuses any dump that isn't the one in rom.sha1.

    python -X utf8 tools/build.py                       # the English of script/, Japanese where it has none
    python -X utf8 tools/build.py --marker              # build/marker.iso: "[id] filler" in every line without English
    python -X utf8 tools/build.py --qa s05_003="Text"   # build/qa.iso: one line replaced, to try a text in the game

Every container is unpacked and packed again, edited or not: with no edits the image is the original, byte for byte
(tests/test_identity.py)."""
import argparse
from pathlib import Path

import check_rom
import cpkx
import eboot
import iso9660
import pgd

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Baka_to_Test_to_Shoukanjuu_Portable_JPN_PSP-MOEMOE.iso"
OUT = ROOT / "build/bakatest_en.iso"
DATA = "/PSP_GAME/USRDIR/DATA/"
DNS = "/PSP_GAME/INSDIR/0000.DNS"
EBOOT = "/PSP_GAME/SYSDIR/EBOOT.BIN"
PICTURES = range(1000, 1190)   # union.cpk entries that end in a checksum


def disc(*paths):
    """{path: bytes} of files on the original disc."""
    with open(ROM, "rb") as f:
        at = {p: (lba, size) for p, lba, size, _ in iso9660.listing(f)}
        out = {}
        for p in paths:
            f.seek(at[p][0] * 2048)
            out[p] = f.read(at[p][1])
    return out


def pack(edits):
    """{disc path: new bytes}. edits: {(file, id): bytes}, id None for whole files: lt.bin, pr.bin, EBOOT (the decrypted
    ELF) and other disc paths; checksums and the signature are redone here."""
    old = disc(*(DATA + n for n in ("sc.cpk", "union.cpk", "lt.bin", "pr.bin")), DNS, EBOOT)
    new, used = {}, set()
    for path, i in edits:
        if path[0] == "/":
            used.add((path, i))
            if path != EBOOT:
                new[path] = edits[path, i]

    def take(name, i, orig):
        used.add((name, i))
        return edits.get((name, i), orig)

    for name in ("lt.bin", "pr.bin"):
        new[DATA + name] = cpkx.seal(take(name, None, old[DATA + name]))
        # the EBOOT holds their load sizes: engine.py raises lt.bin's
        assert len(new[DATA + name]) == len(old[DATA + name]) or name == "lt.bin" and (EBOOT, None) in edits, name
    sc = {i: cpkx.seal(take("sc.cpk", i, b)) for i, b in cpkx.entries(old[DATA + "sc.cpk"]).items()}
    new[DATA + "sc.cpk"] = cpkx.rebuild(old[DATA + "sc.cpk"], sc)
    elf = eboot.decrypt(old[EBOOT])
    patched = eboot.scenarios(edits.get((EBOOT, None), elf), [len(b) for b in sc.values()])
    if patched != elf:   # an unedited EBOOT stays Sony's: signing again gives other bytes
        new[EBOOT] = eboot.sign(patched)

    if edits and not any(name == "union.cpk" for name, _ in edits):   # slow, and the image has the original already
        assert set(edits) <= used, f"no such file: {set(edits) - used}"
        return new
    un = {}
    for i, b in cpkx.entries(old[DATA + "union.cpk"]).items():
        n = take("union.cpk", i, b)
        # The EBOOT has position tables for these too, and 0000.DNS is encrypted by offset: one moved entry
        # re-encrypts all later ones and the patch would carry them
        assert -(-len(n) // 2048) == -(-len(b) // 2048), f"union.cpk {i} changes its sector count"
        un[i] = cpkx.seal(n) if i in PICTURES else n
    assert set(edits) <= used, f"no such file: {set(edits) - used}"
    new[DATA + "union.cpk"] = cpkx.rebuild(old[DATA + "union.cpk"], un)
    new[DNS] = pgd.build(old[DNS][:0x90], new[DATA + "union.cpk"])
    return new


def build(out=OUT, edits=None):
    check_rom.check()
    out.parent.mkdir(exist_ok=True)
    iso9660.patch(str(ROM), str(out), pack(edits or {}))
    print(f"built {out.as_posix()} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    import english
    import gfx_movies
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--marker", action="store_true", help="a marker text in every untranslated line -> build/marker.iso")
    ap.add_argument("--qa", action="append", default=[], metavar="ID=TEXT", help="other text for a line -> build/qa.iso")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    out = a.out or (OUT.with_name("marker.iso") if a.marker else OUT.with_name("qa.iso") if a.qa else OUT)
    build(out, english.edits(a.marker, dict(q.split("=", 1) for q in a.qa)) | gfx_movies.edits())
