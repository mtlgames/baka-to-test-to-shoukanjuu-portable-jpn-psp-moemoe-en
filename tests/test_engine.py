"""The proportional text code (tools/vwf.c) does what the lint assumes, and the build stores English where it looks for it."""
import faulthandler
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import batches  # noqa: E402
import build  # noqa: E402
import cpkx  # noqa: E402
import eboot  # noqa: E402
import enfont  # noqa: E402
import engine  # noqa: E402
import english  # noqa: E402
import gametext as gt  # noqa: E402

pytestmark = pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
STACK, FONT, TEXT, TEXTURE = 0x09F00000, 0x09000000, 0x09100000, 0x09200000


@pytest.fixture(scope="module")
def marked():
    return english.edits(True)


def loaded(elf, base):
    """The first segment as a PSP loader leaves it in memory at base."""
    m = bytearray(elf[gt.V:gt.V + 0x15F2C4])
    ph = struct.unpack_from("<8I", elf, 0x34 + 64)
    rel = [struct.unpack_from("<II", elf, s) for s in range(ph[1], ph[1] + ph[4], 8)]
    for i, (v, info) in enumerate(rel):
        kind, where, what = info & 255, info >> 8 & 255, info >> 16 & 255
        if where or not kind:
            continue
        w, add = struct.unpack_from("<I", m, v)[0], base + (0x15F2C8 if what else 0)
        if kind == engine.R_32:
            w = w + add & 0xFFFFFFFF
        elif kind == engine.R_26:
            w = w & 0xFC000000 | (w & 0x3FFFFFF) + (add >> 2)
        elif kind == engine.R_LO:
            w = w & 0xFFFF0000 | w + add & 0xFFFF
        else:
            pair = next(r for r in rel[i + 1:] if r[1] & 255 != engine.R_HI)
            assert pair[1] & 255 == engine.R_LO, hex(v)
            lo = struct.unpack_from("<h", m, pair[0])[0]   # not relocated yet: LO entries come after
            w = w & 0xFFFF0000 | ((w << 16) + lo + add + 0x8000 >> 16) & 0xFFFF
        struct.pack_into("<I", m, v, w)
    return bytes(m)


@pytest.mark.parametrize("base", [0x08804000, 0x08A3C100])
def test_string_draws_what_the_lint_measures(marked, base):
    unicorn = pytest.importorskip("unicorn")
    from unicorn import mips_const as r
    faulthandler.disable()   # it reports the access violations Unicorn raises and handles itself on Windows
    text = "Quick brown fox, jumps[n]over: 23 just dogs?"
    uc = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 + unicorn.UC_MODE_LITTLE_ENDIAN)
    uc.mem_map(0x08800000, 0x1800000)
    uc.mem_write(base, loaded(marked[build.EBOOT, None], base))
    codes = gt.encode(text) + [gt.SEP]
    uc.mem_write(TEXT, struct.pack(f"<{len(codes)}H", *codes))
    for size, name, at in ((18, "lt.bin", 0), (14, "pr.bin", 0x32000)):
        uc.mem_write(FONT, marked[name, None][at:at + 0x50000])
        for contiguous in (0, 1):
            step = size if contiguous else size - 2
            uc.mem_write(TEXTURE, bytes(256 * 2 * size))
            for reg, v in (("SP", STACK), ("RA", 0x08800000), ("A0", TEXT), ("A1", 512), ("A2", 0), ("A3", TEXTURE),
                           ("T0", FONT), ("T1", size), ("T2", contiguous)):
                uc.reg_write(getattr(r, "UC_MIPS_REG_" + reg), v)
            uc.emu_start(base + engine_map()["entry_string"], 0x08800000)
            px = uc.mem_read(TEXTURE, 256 * 2 * size)
            for row, line in enumerate(text.split("[n]")):
                want = {}   # pixel on screen -> value, from the glyph sheet
                x = 0
                for before, c in zip(" " + line, line):
                    adv, glyph = enfont.sheet(size)[c]
                    x -= enfont.KERN_J[size] if c == "j" and before != " " else 0
                    want.update({(x + dx, y): v for y, g in enumerate(glyph) for dx, v in enumerate(g) if v})
                    x += adv
                assert x == english.width(line, size)
                got = {}
                for y in range(size):
                    for tx in range(512):
                        v = px[(row * size + y) * 256 + tx // 2] >> tx % 2 * 4 & 15
                        if v:
                            assert tx % size < step, "ink in the overlapped part of a cell"
                            got[tx // size * step + tx % size, y] = v
                assert got == want, (size, contiguous, line)


def engine_map():
    if not hasattr(engine.patch, "map"):
        engine.patch(eboot.decrypt(build.disc(build.EBOOT)[build.EBOOT]))
    return engine.patch.map


def test_eboot_strings_sit_in_lt_bin(marked):
    lt, entries = marked["lt.bin", None], english.load()["eboot.json"]
    n, *table = struct.unpack_from(f"<{1 + 2 * len(entries)}I", lt, engine.STRINGS)
    assert n == len(entries) and len(lt) == engine.LT_SIZE
    for e, ptr, at in zip(entries, table[::2], table[1::2]):
        want = gt.encode(english.finish(e, e["en"] or english.marker(e)))
        assert ptr == int(e["ptr"], 16) and list(struct.unpack_from(f"<{len(want) + 1}H", lt, at)) == want + [gt.SEP], e["id"]


def test_messages_keep_their_page_ends(marked):
    """Same number of messages, each in one piece, in files that still end in their padding."""
    old = cpkx.entries(build.disc(build.DATA + "sc.cpk")[build.DATA + "sc.cpk"])
    for n in (5, 73, 77):
        assert len(gt.messages(marked["sc.cpk", n])) == len(gt.messages(old[n]))
        assert len(marked["sc.cpk", n]) <= 0x1B000   # the load buffer


def test_wrap():
    assert english.wrap("aa bb[n]cc", 18, 1000) == ["aa bb", "cc"]
    for line in english.wrap("The quick brown fox jumps over the lazy dog, Akihisa-kun, again and again.", 18, 120):
        assert english.width(line, 18) <= 120 and line == line.strip()
    assert english.problems("chatter", "word " * 40) and not english.problems("chatter", "Hi.")
    assert english.wrap("pitch-black Himeji-san W-Wait 2-F", 18, 1) == ["pitch-", "black", "Himeji-san", "W-Wait", "2-F"]
    # a profile's first line is a field of its own, narrower than the rest
    assert english.wrap("Japanese History[n]Class 2-F.", 14, (108, 168)) == ["Japanese History", "Class 2-F."]
    assert english.problems("profile", "Japanese and World History[n]Hi.")
    assert not english.problems("profile", "Math[n]Class 2-F, and a hopeless one.")


def test_no_orphaned_last_word():
    """Filling each line left "that?" alone on the last one; the lint has to see the lines as the game shows them."""
    text = "Muttsulini, how come you know a word like that?"
    filled = english.greedy(text, 18, 352)
    assert filled[-1] == "that?" and batches.stub("[n]".join(filled))
    lines = english.wrap(text, 18, 352)
    assert len(lines) == len(filled) and " ".join(lines) == text and not batches.stub("[n]".join(lines))
    entry = {"id": "x", "jp": "ム", "box": "story"}
    assert batches.problems(entry, "Muttsulini, how come you know a word like[n]that?", []) == ["stub last line 'that?'"]
    # wrapped by the build, not in script/: a last word no wrap can save
    assert batches.problems(entry, "W" * 24 + " it.", []) == ["stub last line 'it.'"]


def test_every_box_is_measured():
    """A marker fills its box and still fits; every text group has a width."""
    for entries in english.load().values():
        for e in entries:
            assert e["box"] == "system" or not english.problems(e["box"], english.marker(e)), e["id"]
