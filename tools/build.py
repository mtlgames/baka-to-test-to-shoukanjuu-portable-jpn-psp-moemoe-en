"""Build build/bakatest_en.iso from the clean dump. Refuses any dump that isn't the one in rom.sha1.

    python -X utf8 tools/build.py

Every container is unpacked and packed again, edited or not: with no edits the image is the original, byte for byte
(tests/test_identity.py)."""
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
    """{disc path: new bytes}. edits: {(file, id): bytes}, id None for lt.bin and pr.bin; checksums are redone here."""
    old = disc(*(DATA + n for n in ("sc.cpk", "union.cpk", "lt.bin", "pr.bin")), DNS, EBOOT)
    new, used = {}, set()

    def take(name, i, orig):
        used.add((name, i))
        return edits.get((name, i), orig)

    for name in ("lt.bin", "pr.bin"):
        new[DATA + name] = cpkx.seal(take(name, None, old[DATA + name]))
        # shortcut: these stay the original size, lift it once their load buffers are measured (phase 5)
        assert len(new[DATA + name]) == len(old[DATA + name]), name
    sc = {i: cpkx.seal(take("sc.cpk", i, b)) for i, b in cpkx.entries(old[DATA + "sc.cpk"]).items()}
    new[DATA + "sc.cpk"] = cpkx.rebuild(old[DATA + "sc.cpk"], sc)
    elf = eboot.decrypt(old[EBOOT])
    patched = eboot.scenarios(elf, [len(b) for b in sc.values()])
    if patched != elf:   # an unedited EBOOT stays Sony's: signing again gives other bytes
        new[EBOOT] = eboot.sign(patched)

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
    build()
