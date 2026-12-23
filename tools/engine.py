"""Compile tools/vwf.c and link it into the decrypted EBOOT, over the functions it replaces.

    python -X utf8 tools/engine.py      # compile, link, print where each function went (needs pip install ziglang)

Library: patch(elf) -> elf. The EBOOT is relocatable: relocations of overwritten code are blanked and the new
code's are added, so the module still loads at any address. Addresses are vaddrs (docs/re/text-engine.md)."""
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

SRC = Path(__file__).with_name("vwf.c")
V = 0xC0        # file offset - vaddr
FLAGS = ("-target mipsel-linux-musl -mcpu=mips2 -msoft-float -fno-pic -mno-abicalls -mno-gpopt -Os -ffreestanding -ffunction-sections "
         "-fomit-frame-pointer -fno-builtin -fno-unwind-tables -fno-asynchronous-unwind-tables -fno-sanitize=all "
         "-Wall -Werror=implicit-function-declaration -Wno-parentheses -Wno-sign-compare -Wno-option-ignored").split()

# replaced or never called: the new code goes here. The first address of a STUBS entry becomes a jump
FREE = [(0x6C8C, 0x6CD4), (0x6D58, 0x6DE0), (0x82BA0, 0x82C9C), (0xA218, 0xA4A0), (0x6E84, 0x702C), (0x82834, 0x82A24),
        (0x82344, 0x823E8), (0x82420, 0x827DC), (0x538FC, 0x53B88), (0x81F54, 0x82260), (0x741FC, 0x74294)]
STUBS = {0x81F54: "entry_copy"}   # 15 callers
CALLS = {0x14158: "load_strings", 0x2CEC:"type_glyphs", 0x2D24: "type_glyphs", 0x83018: "story_glyph", 0x2C0: "clear_name",
         0x82814:"story_name", 0x82F18: "story_name",
         0x58470: "chat_name", 0x65110: "entry_string", 0x82308: "entry_string", 0x538A4: "entry_board", 0x538D4: "entry_board",
         0x71D54: "entry_board", 0x3BFB4: "entry_board",
         0x53F14: "window_longest", 0x54054: "window_row", 0x3E414: "title_width", 0x54B90: "title_width", 0x5706C: "title_width",
         0x7534C: "first_row", 0x790B8: "first_row", 0x790DC: "first_row"}
DEAD_CALLS = [0x2AB4, 0x10528, 0x105B4]   # to freed functions (choices, pop-ups), only from opcodes no script has
GAME = {"section": 0x889D4, "board_string": 0x534B8, "wrap": 0x82B38, "record": 0x64E00, "record_newline": 0x64DC0,
        "draw_texture": 0x82260, "cursor": 0x1578B0, "typed": 0x2EAB14, "message_pc": 0x2E9EB4,
        "font18": 0x2EAFE8, "work": 0x2EAFF0,"chat": 0x30BEA0, "load_files": 0x13D78, "module": 0}
STRINGS, LT_SIZE = 0x4E7B0, 0x57800   # (LT_SIZE: 0x50000 + at most 0x7800) lt.bin: the English EBOOT strings start behind the glyphs; the file's new size
VARS = {"pen_story": 2, "pen_chat": 2, "last": 2, "first": 2, "board": 1}   # bytes, at the start of the first free range
WORDS = {   # vaddr: (original instruction, new one)
    0x15C7C: (0x2484E800, 0x24840000 | LT_SIZE & 0xFFFF), 0x153E98: (0x4E800, LT_SIZE), 0x153E9C: (157, LT_SIZE // 2048),   # lt.bin's buffer, load size
    0x5847C: (0xA2040000, 0xA2030000),   # sb a0 -> sb v1: chat_name's pixels, not the name's length
    # chatter name plates, right and left speaker: x + (81 - pixels) / 2 (was (6 - length) * 7), always 8 cells (the rest is empty)
    **{at + i: w for at in (0x597E0, 0x59838) for i, w in ((0, (0x34040006, 0x34040051)), (8, (0x000428C0, 0x00042043)),
                                                          (12, (0x00A42023, 0)), (32, (0x323100FF, 0x34110008)))},
    # copy(): most characters, + 0x100 for the 14 px font, + 0x200 for cells without overlap (sound list)
    **{v: (0x34070000 | old, 0x340700FF) for v, old in {0x6CB80: 15, 0x6CC10: 15, 0x6F5E8: 15, 0x6F688: 15, 0x771B0: 20,
                                                        0x7968C: 20, 0x79E38: 100}.items()},
    **{v: (0x34070014, 0x340702FF) for v in (0x71BC8, 0x71C38, 0x71C58, 0x71CFC)},
    **{v: (0x34070064, 0x340701FF) for v in (0x75888, 0x76678, 0x77FCC)},
    # quick save list: 31 characters of a row (20), the last of its 32 words must stay FFFF; its strip is one quad (string()'s
    # contiguous flag)
    0x64DE4: (0x34060014, 0x3406001F), 0x64E30: (0x28C70014, 0x28C7001F), 0x64F4C: (0x34070014, 0x3407001F),
    0x64F8C: (0x34070014, 0x3407001F), 0x64EDC: (0x96450028, 0x9645003E), 0x64EEC: (0x96450068, 0x9645007E),
    0x64EF8: (0x964500A8, 0x964500BE), 0x64F04: (0x964500E8, 0x964500FE), 0x65114: (0x00005025, 0x340A0001),
    # chatter bubble 96 px wider: left cap and middle of the right speaker's, right cap of the left speaker's, middle width,
    # text x of the right speaker, cells per row (10 -> 18 of 12 px)
    0x59B28: (0x340500AC, 0x3405004C), 0x59B2C: (0x341200C0, 0x34120060), 0x59BA4: (0x34050120, 0x34050180),
    0x59C3C: (0x34050072, 0x340500D2), 0x5992C: (0x341300BA, 0x3413005A), 0x59994: (0x3411000A, 0x34110012),
    0x599FC: (0x3404000A, 0x34040012),
    # title_width() gives pixels: card titles at 146 - width / 2 (was 97 + (7 - cells) * 7), tile names at (126 - width) / 2 + 2
    0x54C20: (0x34040007, 0x00112042), 0x54C24: (0x00912023, 0x24050092), 0x54C28: (0x000428C0, 0x00A42023), 0x54C2C: (0x00A42023, 0),
    0x54C30: (0x24840061, 0x24840000),
    0x570F8: (0x34040007, 0x00122042), 0x570FC: (0x00922023, 0x24050092), 0x57100: (0x000428C0, 0x00A42023), 0x57104: (0x00A42023, 0),
    0x57108: (0x24840061, 0x24840000),
    0x3E41C: (0x34040009, 0x3404007E), 0x3E424: (0x00042900, 0), 0x3E428: (0x00A42823, 0), 0x3E42C: (0x00A42023, 0),
    # window_longest() and window_row() give cells + pixels << 8: frame width, middle and centred rows go by pixels
    0x53F1C: (0x305700FF, 0x0040B821), 0x53F4C: (0x00002812, 0x00172A02), 0x53FC8: (0x00004012, 0x00174202), 0x54068: (0x00002812, 0x00052A03),
    # first_row() gives pixels: a profile's first line centred in 108 + 3 px, a stage's in 168 + 3 (was (9 or 14 - cells) * 12);
    # the 3 px put the ink's middle where the original's is, measured
    0x75354: (0x34040009, 0x3404006F), 0x790B4: (0x3411000E, 0x341100AB),
    **{v: (old, 0) for at in (0x7535C, 0x790C4, 0x790E8) for v, old in ((at, 0x00842821), (at + 4, 0x00852021), (at + 8, 0x00042080))},
    # exam score box: "5000pt -> 3720pt" at 50 + (14 - characters) * 4, under the centred first row (was 10 + ... * 7)
    0x3BC64: (0x000428C0, 0x00042880), 0x3BC68: (0x00A42023, 0x00A02021), 0x3BC78: (0x2484000A, 0x24840032),
    # save and load: ":wed" 8 px left, where the day sign was
    0x69210: (0x340500FE, 0x340500F6), 0x69228: (0x34050104, 0x340500FC), 0x69240: (0x3405010A, 0x34050102), 0x69258: (0x34050110, 0x34050108),
    0x69FD4: (0x340500FE, 0x340500F6), 0x69FFC: (0x34060104, 0x340600FC),
    # options screen, x of each part of a label ("Message" + "Auto" + "Speed"): sprite, x; then x of Normal, Fast and Instant
    **{v: (old << 16 | sprite, new << 16 | sprite) for v, sprite, old, new in (
        (0x13C9BC, 23, 36, 33), (0x13C9C8, 23, 24, 20), (0x13C9E0, 21, 52, 50), (0x13C9E4, 23, 76, 70), (0x13C9F8, 26, 64, 59),
        (0x13CA04, 27, 64, 59), (0x13CA08, 26, 102, 94), (0x13CA10, 34, 64, 59))},
    0x13CA6C: (270 << 16 | 49, 264 << 16 | 49), 0x13CA78: (322 << 16 | 50, 321 << 16 | 50), 0x13CA84: (378 << 16 | 51, 370 << 16 | 51),
    # 0x58794: move a0, s0 (glyph); jal chat_glyph; move a1, v0 (font); b to its own cursor + 1; nop
    0x5884C: (0x9224000E, 0x02002025), 0x58850: (0x9225000D, "chat_glyph"), 0x58854: (0x00042200, 0x00402825),
    0x58858: (0x00852021, 0x10000010), 0x5885C: (0x00042900, 0),
}
R_32, R_26, R_HI, R_LO = 2, 4, 5, 6


def compile_c():
    """{section name: (code, [(offset, type, symbol)])}"""
    with tempfile.TemporaryDirectory() as d:
        o = Path(d) / "vwf.o"
        subprocess.run([sys.executable, "-m", "ziglang", "cc", *FLAGS, "-c", str(SRC), "-o", str(o)], check=True)
        b = o.read_bytes()
    shoff, = struct.unpack_from("<I", b, 32)
    n, strndx = struct.unpack_from("<HH", b, 48)
    sh = [struct.unpack_from("<10I", b, shoff + 40 * i) for i in range(n)]

    def text(table, at):
        at += sh[table][4]
        return b[at:b.index(b"\0", at)].decode()

    names = [text(strndx, s[0]) for s in sh]
    symtab = next(s for s in sh if s[1] == 2)
    code = {names[i][6:]: (b[s[4]:s[4] + s[5]], []) for i, s in enumerate(sh) if names[i].startswith(".text.")}
    for i, s in enumerate(sh):
        if s[5] and names[i].startswith((".data", ".bss", ".rodata", ".sdata", ".sbss")):
            sys.exit(f"{names[i]}: the linker places code only, no constants or variables")
        if s[1] == 9 and names[s[7]].startswith(".text."):
            for at in range(s[4], s[4] + s[5], 8):
                off, info = struct.unpack_from("<II", b, at)
                name, _, _, _, _, shndx = struct.unpack_from("<IIIBBH", b, symtab[4] + 16 * (info >> 8))
                code[names[s[7]][6:]][1].append((off, info & 255, text(symtab[6], name) or names[shndx][6:]))
    return code


def place(code):
    """{symbol: vaddr}: largest function first into the smallest free range that holds it."""
    room, at = [[a + (8 if a in STUBS else 0), b] for a, b in FREE], dict(GAME)
    for name, size in VARS.items():
        at[name] = room[0][0]
        room[0][0] += size
    room[0][0] = room[0][0] + 3 & ~3
    for name in sorted(code, key=lambda k: -len(code[k][0])):
        size = len(code[name][0])
        r = min((r for r in room if r[1] - r[0] >= size), key=lambda r: r[1] - r[0], default=None)
        if r is None:
            sys.exit(f"no free range holds {name} ({size} bytes): {room}")
        at[name] = r[0]
        r[0] += size + 3 & ~3
    return at


def patch(elf):
    e, code = bytearray(elf), compile_c()
    at = place(code)
    ph = struct.unpack_from("<8I", e, 0x34 + 64)
    assert ph[0] == 0x700000A0
    slots = range(ph[1], ph[1] + ph[4], 8)
    rel = {s: struct.unpack_from("<II", e, s) for s in slots}

    def word(v):
        return struct.unpack_from("<I", e, v + V)[0]

    def put(v, w):
        struct.pack_into("<I", e, v + V, w)

    def inside(v):
        return any(a <= v < b for a, b in FREE)

    # who still points into the code that goes away
    edited = {v for v, _ in WORDS.items()} | set(DEAD_CALLS)
    blank = []
    for s, (v, info) in rel.items():
        if info >> 8 & 0xFF:   # the relocated word lies in the .bss segment
            continue
        if inside(v) or v in edited:
            blank.append(s)
        elif info & 0xFF == R_26 and v not in CALLS:
            to = (word(v) & 0x3FFFFFF) << 2
            assert not inside(to) or to in STUBS, f"{v:06x} calls {to:06x}, which is overwritten"
        elif info & 0xFF == R_32 and not info >> 16:
            assert not inside(word(v)), f"{v:06x} points to {word(v):06x}, which is overwritten"
    for s in blank:
        struct.pack_into("<II", e, s, rel[s][0], 0)
    for a, b in FREE:
        e[a + V:b + V] = bytes(b - a)

    single, pairs = [], {}   # relocations: jumps; address -> ([hi], [lo])
    for name, (body, rels) in code.items():
        e[at[name] + V:at[name] + V + len(body)] = body
        for off, kind, sym in rels:
            v, to = at[name] + off, at[sym]
            w = word(v)
            if kind == R_26:
                assert not to & 3
                put(v, w + (to >> 2))   # w has the offset into the section, for a jump inside a function
                single.append((v, R_26))
                continue
            assert kind in (R_HI, R_LO), (name, off, kind)
            offset = w & 0xFFFF   # into the symbol
            for base in (0, 0x4000):   # link address and usual load address: the HI16 must suit both
                assert to + base + 0x8000 >> 16 == to + base + offset + 0x8000 >> 16, (name, off, "HI16 differs")
            assert kind == R_LO or not offset
            put(v, w & 0xFFFF0000 | (to + 0x8000 >> 16 if kind == R_HI else to + offset & 0xFFFF))
            pairs.setdefault(to, ([], []))[kind - R_HI].append((v, kind))
    for v, name in STUBS.items():
        put(v, 2 << 26 | at[name] >> 2)
        single.append((v, R_26))
    for v, name in CALLS.items():
        w, = struct.unpack_from("<I", elf, v + V)
        to = (w & 0x3FFFFFF) << 2
        assert w >> 26 == 3 and (inside(to) or to in (0x534E4, 0x82344, 0x82260, 0x13D78)), f"{v:06x}: {w:08x} is not the call to replace"
        put(v, 3 << 26 | at[name] >> 2)
    for v in DEAD_CALLS:
        assert word(v) >> 26 == 3
        put(v, 0)
    for v, (old, new) in WORDS.items():
        assert word(v) == old, f"{v:06x}: {word(v):08x}, expected {old:08x}"
        if isinstance(new, str):
            new = 3 << 26 | at[new] >> 2
            single.append((v, R_26))
        put(v, new)

    # The new ones go behind the last relocation, in the program header (the PSP reads it) and in the last .rel section
    # (PPSSPP reads those). A loader takes the entry right after a run of HI16 as their LO16, hence the order
    new = b"".join(struct.pack("<II", *r) for r in single + [r for hi, lo in pairs.values() for r in hi + lo])
    end = ph[1] + ph[4]
    shoff, = struct.unpack_from("<I", e, 32)
    last = 0
    for h in range(shoff, shoff + 40 * struct.unpack_from("<H", e, 48)[0], 40):
        kind, at_file, size = (struct.unpack_from("<I", e, h + o)[0] for o in (4, 16, 20))
        if kind == 0x700000A0 and at_file + size == end:
            last = h
        elif at_file >= end:   # the empty symbol and string tables
            struct.pack_into("<I", e, h + 16, at_file + len(new))
    assert last
    struct.pack_into("<I", e, last + 20, struct.unpack_from("<I", e, last + 20)[0] + len(new))
    struct.pack_into("<I", e, 0x34 + 64 + 16, ph[4] + len(new))
    e[end:end] = new
    patch.map = {k: at[k] for k in code}
    patch.left = sum(b - a for a, b in FREE) - sum(len(c) for c, _ in code.values())
    return bytes(e)


if __name__ == "__main__":
    import build
    import eboot
    out = patch(eboot.decrypt(build.disc(build.EBOOT)[build.EBOOT]))
    for k, v in sorted(patch.map.items(), key=lambda x: x[1]):
        print(f"{v:06x} {k}")
    print(patch.left, "bytes left")
    (build.ROOT / "work/eboot_en.elf").write_bytes(out)
