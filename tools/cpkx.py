"""CPKs of this game: the @UTF tables (header, ITOC) are XORed with CRI's fixed keystream. Format: docs/re/containers.md.

    python -X utf8 tools/cpkx.py plain IN.cpk OUT.cpk    # same archive, tables in the clear (the skill's cpk.py reads it)
    python -X utf8 tools/cpkx.py recon                   # rebuild the recon tree under work/ from the disc

recon writes work/disc/ (every disc file), work/sc/NNN.bin, work/un/NNNN.bin (entries by ID) and work/eboot.elf.
crypt() is its own inverse. File data is never touched."""
import struct
import sys
import tempfile
from pathlib import Path

from skill import SCRIPTS

sys.path.append(SCRIPTS)
ROOT = Path(__file__).resolve().parents[1]
TAGS = (b"CPK ", b"TOC ", b"ITOC", b"ETOC", b"GTOC")


def crypt(b):
    out, m = bytearray(b), 0x655F
    for i in range(len(out)):
        out[i] ^= m & 0xFF
        m = m * 0x4115 & 0xFFFFFFFF
    return bytes(out)


def seal(b):
    """b (scenario file, picture entry, lt.bin or pr.bin) with its 16-byte trailer recomputed: the game checks it."""
    n = len(b) - 16
    q = struct.unpack(f"<{n // 8}Q", b[:n])
    return b[:n] + struct.pack("<2Q", *((0x1111111111111111 + sum(q[i::2])) % 2**64 for i in (0, 1)))


def plain(data):
    """CPK bytes with every table chunk that starts on a 2048 boundary decrypted, plus the list of (tag, offset, size)."""
    out, found = bytearray(data), []
    enc = crypt(b"@UTF")
    for off in range(0, len(data), 2048):
        if data[off:off + 4] in TAGS and data[off + 16:off + 20] == enc:
            size = struct.unpack_from("<Q", data, off + 8)[0]
            out[off + 16:off + 16 + size] = crypt(data[off + 16:off + 16 + size])
            found.append((data[off:off + 4].decode(), off, size))
    return bytes(out), found


def entries(data):
    """{id: bytes} of a CPK as it is on the disc."""
    import cpk
    clear, _ = plain(data)
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "a.cpk"
        p.write_bytes(clear)
        _, ents = cpk.open_cpk(str(p))
        return {e.id: clear[e.off:e.off + e.csize] for e in ents}


def recon():
    import iso9660
    import pyeboot

    from build import ROM
    work, disc = ROOT / "work", ROOT / "work/disc"
    with open(ROM, "rb") as f:
        for path, lba, size, _ in iso9660.listing(f):
            dst = disc / path.lstrip("/")
            dst.parent.mkdir(parents=True, exist_ok=True)
            f.seek(lba * 2048)
            dst.write_bytes(f.read(size))
    for name, folder, fmt in (("sc", "sc", "{:03d}"), ("union", "un", "{:04d}")):
        (work / folder).mkdir(parents=True, exist_ok=True)
        for i, b in entries((disc / f"PSP_GAME/USRDIR/DATA/{name}.cpk").read_bytes()).items():
            (work / folder / f"{fmt.format(i)}.bin").write_bytes(b)
    assert pyeboot.decrypt(str(disc / "PSP_GAME/SYSDIR/EBOOT.BIN"), str(work / "eboot.elf"))


if __name__ == "__main__":
    if sys.argv[1:] == ["recon"]:
        recon()
    elif len(sys.argv) == 4 and sys.argv[1] == "plain":
        out, found = plain(Path(sys.argv[2]).read_bytes())
        Path(sys.argv[3]).write_bytes(out)
        print(found)
    else:
        sys.exit(__doc__)
