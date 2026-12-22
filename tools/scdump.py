"""Read-only listing of the scenario files (sc.cpk entries 0-83): opcodes and decoded text. Format: docs/re/script.md.

    python -X utf8 tools/scdump.py N [N ...]     # needs work/sc/NNN.bin (cpkx.py recon)
"""
import struct
import sys
from pathlib import Path

from jpfont import CHARS

ROOT = Path(__file__).resolve().parents[1]
CODE = 0x2000   # bytecode start inside an entry
# u16 arguments per opcode; every opcode the 84 files use
ARGS = {0xFF0A: 1, 0xFF0B: 1, 0xFF0C: 0, 0xFF2C: 0, 0xFF2D: 0, 0xFF2E: 0, 0xFF30: 1, 0xFF31: 1, 0xFF32: 2, 0xFF33: 2,
        0xFF34: 0, 0xFF67: 2, 0xFF68: 2, 0xFF69: 2, 0xFF6A: 0, 0xFF74: 1, 0xFF88: 1, 0xFFB3: 0, 0xFFB4: 2, 0xFFDA: 0,
        0xFFE0: 0, 0xFFE4: 0, 0xFFEC: 1, 0xFFED: 0, 0xFFEE: 0, 0xFFF0: 1, 0xFFF3: 0, 0xFFF4: 1, 0xFFF5: 1, 0xFFF6: 1,
        0xFFF7: 1, 0xFFF8: 1, 0xFFF9: 1, 0xFFFA: 2, 0xFFFB: 0, 0xFFFC: 0, 0xFFFD: 0, 0xFFFE: 0, 0xFFFF: 0}


def load(n):
    return (ROOT / f"work/sc/{n:03d}.bin").read_bytes()


def words(b):
    return struct.unpack(f"<{(len(b) - CODE - 16) // 2}H", b[CODE:-16])


def table(b):
    """(global id of the first message, (byte offset of each message from CODE, ...))"""
    count, = struct.unpack_from("<I", b, 0x84)
    return struct.unpack_from("<I", b)[0], struct.unpack_from(f"<{count}I", b, 0x90)


def entry_points(a):
    """Byte offsets (u32) from CODE where a conversation starts; the first one is the table's own size."""
    return [a[i] | a[i + 1] << 16 for i in range(0, a[0] // 2, 2)]


def listing(a):
    """Yield (word index, opcode or None, args, text) after the entry-point table."""
    i = a[0] // 2
    while i < len(a):
        if a[i] < 0xF000:
            j = i
            while j < len(a) and a[j] < 0xF000:
                j += 1
            yield i, None, (), "".join(CHARS[v] if v < len(CHARS) else f"[{v:04X}]" for v in a[i:j])
        else:
            j = i + 1 + ARGS[a[i]]
            yield i, a[i], a[i + 1:j], ""
        i = j


if __name__ == "__main__":
    for n in map(int, sys.argv[1:]):
        b = load(n)
        a = words(b)
        base, offs = table(b)
        print(f"# {n} base={base} messages={len(offs)} entry points={len(entry_points(a))}")
        out = []
        for i, op, args, text in listing(a):
            if op is None:
                out.append(text)
            else:
                out.append(("\n" if op in (0xFFF0, 0xFFF7, 0xFFFC) else "") + f"<{op & 0xFF:02X}{''.join(f' {x}' for x in args)}>")
        print("".join(out).rstrip("\u3000"))
