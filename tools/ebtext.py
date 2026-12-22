"""Read-only listing of the glyph-number strings in the decrypted EBOOT (u16 glyph numbers, control codes >= 0xFF00).

    python -X utf8 tools/ebtext.py [--min N]     # needs work/eboot.elf (cpkx.py recon)

Prints file offset, vaddr, length and text of every run of at least N glyphs (default 4) that reads as Japanese, 2-aligned,
in the read-only data and .data. A heuristic for finding tables, not the extractor."""
import argparse
import re
import struct
from pathlib import Path

from jpfont import CHARS

ROOT = Path(__file__).resolve().parents[1]
LO, HI = 0x12C640, 0x15F468   # file offsets: .rodata start .. .data end
WORD = re.compile("[ぁ-んァ-ヶー一-龠々]{2}")   # code and tables read as glyphs alternate symbols and single kana


def is_text(s):
    return 3 * len("".join(WORD.findall(s))) >= len(s.replace("　", ""))


def runs(b, least=4):
    """Yield (file offset, [glyph numbers and control codes]) of each candidate run."""
    a = struct.unpack_from(f"<{(HI - LO) // 2}H", b, LO)
    i = 0
    while i < len(a):
        j = i
        while j < len(a) and (0 < a[j] < len(CHARS) or a[j] >= 0xFFF0) or (j < len(a) and a[j] == 0 and j > i and a[j - 1]):
            j += 1
        run = a[i:j]
        if len(run) >= least and is_text(show(run)):
            yield LO + 2 * i, run
        i = j + 1


def show(run):
    return "".join(CHARS[v] if v < len(CHARS) else f"<{v & 0xFF:02X}>" for v in run)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--min", type=int, default=4)
    for off, run in runs((ROOT / "work/eboot.elf").read_bytes(), ap.parse_args().min):
        print(f"{off:06X} {off - 0xC0:06X} {len(run):4} {show(run)}")
