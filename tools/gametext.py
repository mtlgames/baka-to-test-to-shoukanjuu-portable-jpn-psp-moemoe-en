"""The game's text as JSON in script/, and back to bytes. Formats: docs/re/script.md.

    python -X utf8 tools/gametext.py dump     # writes the files script/ doesn't have yet, never touches an existing one

script/sc/scNN.json   messages of scenario file NN; id sNN_MMM, MMM = the message number (warp.py: story:NN;msg:MMM)
script/names.json     the speaker names those messages use
script/eboot.json     strings the game's font draws; id TABLE_NNN as in warp.py's text:TABLE, plus three single ones
script/system.json    UTF-8 text the PSP's own dialogs draw: save, load and install; PARAM.SFO's title. max = bytes

[n] is a line break, [XXXX] any other code. The break and page code that end every message are not in its text.
"""
import json
import re
import struct
import sys
from pathlib import Path

import build
import cpkx
import eboot
import enfont
import scdump
from jpfont import CHARS

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"
SFO = "/PSP_GAME/PARAM.SFO"
CODES = {**{c: i for i, c in enumerate(CHARS)}, **{c: enfont.code(c) for c in enfont.CHARS}}
NL, SEP, PAGE, END, MSG = 0xFFFE, 0xFFFF, 0xFFFB, 0xFFFD, 0xFFF0
V = 0xC0   # file offset - vaddr in the first segment of the decrypted ELF, which holds all text

# table -> (vaddr of its pointers, entries); each string has exactly this one pointer
TABLES = {"board": (0x157108, 129), "tile": (0x15730C, 10), "card": (0x157334, 36), "effect": (0x1573C4, 34),
          "album": (0x157650, 21), "scene": (0x1576A8, 12), "sound": (0x1576D8, 11), "players": (0x157708, 1),
          "stage": (0x15770C, 9), "end_condition": (0x157730, 1), "turn_order": (0x157734, 1), "profile": (0x157738, 9)}
# first number of each run of table "board" -> the box that draws it (0x53758's callers, docs/re/text-engine.md)
BOARD = {0: "tile_name", 10: "sell_type", 20: "tile_class", 27: "tile_owner", 36: "banner_name", 45: "banner", 47: "ask_raise",
         48: "unused", 49: "ask_buy", 50: "banner_verb", 51: "unused", 52: "lap_bonus", 53: "banner", 54: "banner_verb", 55: "ask_sell",
         56: "ask_exam", 57: "ask_rent", 58: "ask_card", 60: "ask_who", 61: "ask_where", 63: "unused", 64: "banner", 65: "unused",
         73: "ask_buy", 74: "yes_no", 76: "unused", 81: "goal", 83: "effect_head", 84: "tile_label", 85: "tile_name",
         86: "tile_label", 87: "tile_owner", 88: "unused", 99: "exam_wait", 100: "exam_score", 103: "unused", 104: "banner"}
# vaddrs of the UTF-8 strings; code loads each address with lui/addiu, so English stays in the string's own slot
SYSTEM = (0x137EA8, 0x13AE90, 0x13AEC8, 0x13AEE0, 0x13AF20, 0x13AFF0, 0x13B058, 0x13B1F8, 0x13B230, 0x13B248, 0x13B31C,
          0x13B3F0, 0x13B4C0, 0x13B51C, 0x13B550, 0x13B584, 0x13B5B8, 0x13B5E8, 0x13B648, 0x13B6A8, 0x13B6F0)


def decode(codes):
    return "".join("[n]" if c == NL else CHARS[c] if c < len(CHARS) else f"[{c:04X}]" for c in codes)


def encode(text):
    out = []
    for t in re.findall(r"\[[^\]]*\]|.", text, re.S):
        out.append(NL if t == "[n]" else int(t[1:-1], 16) if len(t) > 1 else CODES[t])
    return out


def messages(b):
    """[(speaker, text)] of a scenario entry."""
    a, out = scdump.words(b), []
    for at in scdump.table(b)[1]:
        i = at // 2 + 2
        sep = a.index(SEP, i)
        end = next(k for k in range(sep, len(a)) if a[k] in (PAGE, END))
        assert a[at // 2] == MSG and a[end - 1] == NL
        out.append((decode(a[i:sep]), decode(a[sep + 1:end - 1])))
    return out


def rebuild(b, msgs):
    """The scenario entry with other messages: [(speaker, text)], one per message. build.pack() redoes the checksum."""
    a, (_, offs) = scdump.words(b), scdump.table(b)
    assert len(msgs) == len(offs)
    ops = list(scdump.listing(a))
    assert ops[-1][1] is None and not ops[-1][3].strip("\u3000")   # the padding, not copied
    out, moved, skip = list(a[:a[0] // 2]), {}, 0
    new = dict(zip(offs, msgs))
    for (i, op, _, _), (after, *_) in zip(ops, ops[1:]):
        if i < skip:   # inside a replaced message
            continue
        moved[2 * i] = 2 * len(out)
        if op == MSG:
            speaker, text = new[2 * i]
            out += [*a[i:i + 2], *encode(speaker), SEP, *encode(text), NL]
            skip = next(k for k in range(i, len(a)) if a[k] in (PAGE, END))
        else:
            out += a[i:after]
    head = bytearray(b[:scdump.CODE])
    struct.pack_into(f"<{len(offs)}I", head, 0x90, *(moved[o] for o in offs))
    code = bytearray(struct.pack(f"<{len(out)}H", *out))
    points = scdump.entry_points(a)
    struct.pack_into(f"<{len(points)}I", code, 0, *(moved[p] for p in points))
    used = len(head) + len(code) + 16
    size = max(len(b), -(-used // 2048) * 2048)
    return bytes(head + code) + bytes(size - used) + b[-16:]


def glyphs(elf, v):
    """(codes, vaddr after the end mark) of the string at a vaddr of the decrypted ELF."""
    out = []
    while (c := struct.unpack_from("<H", elf, v + V)[0]) != SEP:
        out.append(c)
        v += 2
    return out, v + 2


def utf8(elf, v):
    return elf[v + V:elf.index(b"\0", v + V)]


def pointers():
    """{id: vaddr of its pointer}"""
    return {f"{t}_{i:03d}": v + 4 * i for t, (v, n) in TABLES.items() for i in range(n)}


def sfo_title(b):
    """(offset, slot size) of TITLE's value in PARAM.SFO."""
    keys, data, n = struct.unpack_from("<3I", b, 8)
    for i in range(n):
        key, _, _, size, at = struct.unpack_from("<HHIII", b, 20 + 16 * i)
        if b[keys + key:].startswith(b"TITLE\0"):
            return data + at, size


def box(key):
    """The box an EBOOT string is drawn in."""
    table, n = key.rsplit("_", 1)
    return BOARD[max(k for k in BOARD if k <= int(n))] if table == "board" else table


def extract():
    """{path under script/: entries}, all English empty."""
    disc = build.disc(build.DATA + "sc.cpk", build.EBOOT, SFO)
    out, names = {}, {}
    for n, b in cpkx.entries(disc[build.DATA + "sc.cpk"]).items():
        if n == 84:   # not a scenario file
            continue
        out[f"sc/sc{n:02d}.json"] = [
            {"id": f"s{n:02d}_{i:03d}", "box": "story" if n < 74 else "chatter", "speaker": s, "jp": t, "en": ""}
            for i, (s, t) in enumerate(messages(b))]
        names.update(dict.fromkeys(s for s, _ in messages(b)))
    out["names.json"] = [{"id": f"name_{i:02d}", "box": "name", "jp": s, "en": ""} for i, s in enumerate(names)]
    elf = eboot.decrypt(disc[build.EBOOT])
    out["eboot.json"] = [{"id": k, "box": box(k), "ptr": f"{p:06X}",
                          "jp": decode(glyphs(elf, struct.unpack_from("<I", elf, p + V)[0])[0]), "en": ""}
                         for k, p in pointers().items()]
    # slot: the string and its padding to the next multiple of 4
    out["system.json"] = [{"id": f"sys_{v:06X}", "box": "system", "max": len(s := utf8(elf, v)) // 4 * 4 + 3,
                           "jp": s.decode().replace("\n", "[n]"), "en": ""} for v in SYSTEM]
    at, size = sfo_title(disc[SFO])
    title = disc[SFO][at:at + size].split(b"\0")[0].decode()
    out["system.json"].append({"id": "sfo_title", "box": "system", "max": size - 1, "jp": title, "en": ""})
    return out


if __name__ == "__main__":
    if sys.argv[1:] != ["dump"]:
        sys.exit(__doc__)
    for name, entries in extract().items():
        path = SCRIPT / name
        if path.exists():
            print("kept", name)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(entries, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print("wrote", name, len(entries))
