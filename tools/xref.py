"""RE helper over the decrypted ELF (work/eboot.elf): who refers to a vaddr, and disassembly.

    python -X utf8 tools/xref.py refs ADDR[-END] ...    # jal/j/branch, relocated words, lui/lo pairs (load/store shown)
    python -X utf8 tools/xref.py dis START [END]        # END default: through the function's jr $ra + delay slot
"""
import struct
import sys
from pathlib import Path

import capstone

ELF = Path(__file__).resolve().parents[1] / "work/eboot.elf"
V = 0xC0
TEXT_END = 0x12C000


def load():
    return ELF.read_bytes()


def disasm(e, v, n=4):
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 + capstone.CS_MODE_LITTLE_ENDIAN)
    md.skipdata = True
    for i in md.disasm(e[v + V:v + V + n], v):
        yield i.address, i.mnemonic, i.op_str


def refs(e, lo, hi):
    lui = {}   # register -> (value, where), cleared at a function's end
    for v in range(0, TEXT_END, 4):
        w = struct.unpack_from("<I", e, v + V)[0]
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        s = imm - 0x10000 if imm & 0x8000 else imm
        if op in (2, 3) and lo <= (w & 0x3FFFFFF) << 2 < hi:
            yield v, "jal" if op == 3 else "j"
        elif (op in (1, 4, 5, 6, 7, 20, 21, 22, 23)) and lo <= v + 4 + s * 4 < hi:
            yield v, "branch"
        elif op == 15:
            lui[rt] = (imm << 16, v)
        elif op in (9, 13) or op >= 32:
            if rs in lui and v - lui[rs][1] < 0x80:
                a = lui[rs][0] + (imm if op == 13 else s)
                if lo <= a < hi:
                    yield v, f"{next(disasm(e, v))[1]} {a:#x}"
            if op in (9, 13) and rt != rs:
                lui.pop(rt, None)
    for o in range(TEXT_END + V, len(e) - 3, 4):
        if lo <= struct.unpack_from("<I", e, o)[0] < hi:
            yield o - V, "word"


def func_start(e, v):
    """First instruction after the previous function's jr $ra (guess: no early returns)."""
    while v > 0:
        v -= 4
        if struct.unpack_from("<I", e, v + V)[0] >> 16 == 0x27BD and struct.unpack_from("<h", e, v + V)[0] < 0:
            return v
    return 0


if __name__ == "__main__":
    e = load()
    if sys.argv[1:2] == ["refs"]:
        for a in sys.argv[2:]:
            lo, _, hi = a.partition("-")
            lo = int(lo, 16)
            for v, kind in refs(e, lo, int(hi, 16) if hi else lo + 1):
                print(f"{v:06x} {kind}  in {func_start(e, v + 4):06x}" if v < TEXT_END else f"{v:06x} {kind}")
    elif sys.argv[1:2] == ["dis"]:
        v = int(sys.argv[2], 16)
        end = int(sys.argv[3], 16) if len(sys.argv) > 3 else None
        n = 0
        while v < (end or TEXT_END):
            (_, m, o), = disasm(e, v)
            print(f"{v:06x} {m} {o}")
            v += 4
            if not end and n:
                break
            n = struct.unpack_from("<I", e, v - 4 + V)[0] == 0x03E00008
    else:
        sys.exit(__doc__)
