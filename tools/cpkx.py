"""CPKs of this game: the @UTF tables (header, ITOC) are XORed with CRI's fixed keystream. Format: docs/re/containers.md.

    python -X utf8 tools/cpkx.py plain IN.cpk OUT.cpk    # same archive, tables in the clear (the skill's cpk.py reads it)
    python -X utf8 tools/cpkx.py recon                   # rebuild the recon tree under work/ from the disc

recon writes work/disc/ (every disc file), work/sc/NNN.bin, work/un/NNNN.bin (entries by ID) and work/eboot.elf.
crypt() is its own inverse. File data is never touched."""
import io
import struct
import sys
from pathlib import Path

import cpk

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
    clear, _ = plain(data)
    _, _, ents = cpk.parse(clear[:0x800], io.BytesIO(clear))
    return {e.id: clear[e.off:e.off + e.csize] for e in ents}


def rebuild(data, new):
    """The CPK `data` (as on the disc) with the entries of `new` ({id: bytes}) in it, tables encrypted again."""
    clear, found = plain(data)
    assert [t for t, _, _ in found] == ["CPK ", "ITOC"], found
    f = io.BytesIO(clear)
    info, _, ents = cpk.parse(clear[:0x800], f)
    assert not set(new) - {e.id for e in ents}, "id not in the CPK"
    out = bytearray(cpk.rebuild_itoc(f, info, ents, {str(i): b for i, b in new.items()}))
    for _, off, _ in found:
        end = off + 16 + struct.unpack_from("<Q", out, off + 8)[0]
        out[off + 16:end] = crypt(out[off + 16:end])
    return bytes(out)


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
