"""script/ holds all the text of the original disc, and encodes back to its bytes."""
import json
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402
import cpkx  # noqa: E402
import eboot  # noqa: E402
import ebtext  # noqa: E402
import gametext as gt  # noqa: E402
import scdump  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")

# Vaddr ranges of the ELF where the font's strings lie end to end
STRINGS = [(0x139870, 0x13A7B4), (0x13BA9E, 0x13BBF0), (0x13BCCE, 0x13BD4C), (0x13BD98, 0x13C7B0)]


@pytest.fixture(scope="module")
def disc():
    return build.disc(build.DATA + "sc.cpk", build.EBOOT, gt.SFO)


@pytest.fixture(scope="module")
def elf(disc):
    return eboot.decrypt(disc[build.EBOOT])


@pytest.fixture(scope="module")
def sc(disc):
    return cpkx.entries(disc[build.DATA + "sc.cpk"])


def script(name):
    return json.loads((gt.SCRIPT / name).read_text(encoding="utf-8"))


def pointed(elf):
    """{vaddr} every relocated pointer of the ELF aims at, in data and in code (lui + addiu/load)."""
    at, size = next(struct.unpack_from("<I8xI", elf, o + 4) for o in range(52, 148, 32)
                    if struct.unpack_from("<I", elf, o)[0] == 0x700000A0)
    base = (0, 0x15F2C8)   # vaddr of each segment
    out, his, low_seen = set(), [], False
    for o in range(at, at + size, 8):
        where, info = struct.unpack_from("<II", elf, o)
        kind, seg, to = info & 0xFF, info >> 8 & 0xFF, base[info >> 16 & 0xFF]
        word, = struct.unpack_from("<I", elf, where + (gt.V, 0x15F400)[seg])
        if kind == 2:
            out.add(word + to)
        elif kind == 5:   # one low half can serve several high halves before it
            his, low_seen = ([] if low_seen else his) + [word & 0xFFFF], False
        elif kind == 6:
            low_seen = True
            out |= {(hi << 16) + (word & 0xFFFF ^ 0x8000) - 0x8000 + to for hi in his}
    return out


def test_script_is_the_disc_text():
    want = gt.extract()
    assert {p.relative_to(gt.SCRIPT).as_posix() for p in gt.SCRIPT.rglob("*.json")} == set(want)
    keep = ("id", "jp", "speaker", "box", "ptr", "max")
    for name, entries in want.items():
        assert [{k: e[k] for k in keep if k in e} for e in script(name)] == \
               [{k: e[k] for k in keep if k in e} for e in entries], name


def test_scenarios_roundtrip(sc):
    for n in range(84):
        msgs = [(e["speaker"], e["jp"]) for e in script(f"sc/sc{n:02d}.json")]
        assert gt.rebuild(sc[n], msgs) == sc[n], n


def test_longer_messages_move_both_tables(sc):
    for n in (0, 76):   # one entry point, and 85
        msgs = [(s, "ＡＢＣ[n]" * 20 + t) for s, t in gt.messages(sc[n])]
        new = gt.rebuild(sc[n], msgs)
        assert len(new) % 2048 == 0 and len(new) > len(sc[n]) and gt.messages(new) == msgs
        a, old = scdump.words(new), scdump.words(sc[n])
        assert all(a[p // 2] == 0xFFFC for p in scdump.entry_points(a))

        def codes(w):   # everything but the text and the table
            return [(op, args) for _, op, args, _ in scdump.listing(w) if op not in (None, gt.NL)]
        assert codes(a) == codes(old)


def test_eboot_roundtrip(elf):
    """Each string gives its bytes back, and together they fill the string ranges but for padding: nothing is missed."""
    spans = []
    for e in script("eboot.json"):
        v, = struct.unpack_from("<I", elf, int(e["ptr"], 16) + gt.V)
        raw = struct.pack(f"<{len(c := gt.encode(e['jp']))}H", *c) + b"\xff\xff"
        assert elf[v + gt.V:][:len(raw)] == raw, e["id"]
        spans.append((v, v + len(raw)))
    spans.sort()
    for lo, hi in STRINGS:
        inside = [s for s in spans if lo <= s[0] < hi]
        assert inside[0][0] == lo and inside[-1][1] == hi
        for (_, end), (start, _) in zip(inside, inside[1:]):
            assert 0 <= start - end < 4 and not any(elf[end + gt.V:start + gt.V]), hex(end)
        spans = [s for s in spans if s not in inside]
    assert not spans


def test_no_pointer_to_other_text(elf):
    """Every pointer of the EBOOT that leads to Japanese leads to an extracted string."""
    known = {struct.unpack_from("<I", elf, p + gt.V)[0] for p in gt.pointers().values()} | set(gt.SYSTEM)
    others = set()
    for v in pointed(elf) - known:
        if not ebtext.LO <= v + gt.V < ebtext.HI:
            continue
        s = gt.utf8(elf, v)
        if sum(s.count(bytes([c])) for c in range(0xE3, 0xEA)) > 2 and b"\xe3\x81" in s:
            others.add(v)
        if v % 2 == 0:
            codes = struct.unpack_from("<200H", elf, v + gt.V)
            codes = codes[:codes.index(gt.SEP)] if gt.SEP in codes else ()
            if any(codes) and all(c < len(gt.CHARS) or c >= 0xFFF0 for c in codes) \
                    and ebtext.is_text(ebtext.show(codes)):
                others.add(v)
    assert others == {
        0x13AF10, 0x13BA8A, 0x13BA94,   # data that runs into the string after it
        0x12C9D4, 0x131F20,   # tables of numbers
        0x13A368,   # not a pointer: the lw at 0xAB834 uses another lui than the one before it
    }


def test_system_roundtrip(disc, elf):
    *system, title = script("system.json")
    for e in system:
        v = int(e["id"][4:], 16)
        raw = e["jp"].replace("[n]", "\n").encode()
        slot = elf[v + gt.V:][:e["max"] + 1]
        assert slot == raw.ljust(e["max"] + 1, b"\0"), e["id"]
    at, size = gt.sfo_title(disc[gt.SFO])
    assert disc[gt.SFO][at:at + size] == title["jp"].encode().ljust(size, b"\0")
