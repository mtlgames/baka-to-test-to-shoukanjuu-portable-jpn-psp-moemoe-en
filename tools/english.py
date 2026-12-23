"""English text of script/ -> the files of an English build. build.py calls edits().

    python -X utf8 tools/english.py boxes      # every English line fits its box, every box has a shot (docs/boxes.tsv)

BOX says how wide and tall each box is; problems() is what the translation lint and the build check. A line may come
unwrapped: wrap() breaks it at spaces, [n] stays a break."""
import bisect
import functools
import json
import re
import struct
import subprocess
import sys

import build
import cpkx
import eboot
import enfont
import engine
import gametext
import gfx
import gfx_xmb
import sysmsg

# box -> font size, pixels per line (or: of the first line, of the others), lines.
# Measured in the game with the marker build: docs/boxes.tsv
BOX = {
    "story": (18, 352, 3),
    "name": (18, 100, 1),
    "chatter": (14, 216, 2),
    "chatter_name": (14, 70, 1),   # the same names, on the plate of board chatter
    # board: banners join name and verb, ask_buy its two strings
    "banner": (18, 440, 1),
    "banner_name": (18, 120, 1),
    "banner_verb": (18, 300, 1),
    "tile_name": (14, 126, 1),
    "tile": (14, 132, 2),
    "tile_label": (14, 56, 1),
    "tile_class": (14, 72, 1),
    "tile_owner": (14, 72, 1),
    "sell_type": (14, 84, 1),
    "ask_sell": (14, 340, 1),
    "ask_raise": (14, 180, 1),
    "ask_buy": (14, 74, 1),
    "ask_exam": (14, 128, 1),
    "ask_rent": (14, 104, 1),
    "ask_card": (14, 118, 1),
    "ask_who": (18, 264, 1),
    "ask_where": (14, 264, 1),
    "yes_no": (14, 48, 1),
    "lap_bonus": (14, 146, 1),
    "goal": (14, 84, 1),
    "exam_wait": (14, 78, 1),
    "exam_score": (14, 198, 1),
    "card": (14, 98, 1),
    "effect_head": (14, 176, 1),
    "effect": (14, 170, 4),
    "unused": (14, 170, 1),
    # menus
    "album": (18, 190, 1),
    "scene": (18, 192, 1),
    "sound": (18, 228, 1),
    "players": (18, 236, 1),
    "end_condition": (18, 226, 1),
    "turn_order": (18, 230, 1),
    "stage": (14, (168, 168), 7),  # the title must be one line: the game never draws the text's second
    "profile": (14, (108, 168), 5),
}
# Strings the game puts at a fixed x that suited the Japanese: (ids drawn next to each other), the instructions that set x,
# the middle of the box
CENTRE = [
    (("board_055",), (0x40658,), 195), (("board_047",), (0x43218,), 239), (("board_073", "board_049"), (0x431B8,), 242), (("board_052",), (0x4D3C4,), 240),
    (("board_056",), (0x4DA40,), 242), (("board_057",), (0x42FAC,), 239), (("board_060",), (0x34C60,), 240),
    (("board_061",), (0x54DF4,), 240), (("board_058",), (0x54C74,), 204), (("board_059",), (0x54C8C,), 204),
    (("board_074",), (0x4DA58,), 347), (("board_075",), (0x4DA70,), 347), (("board_074",), (0x54CA4,), 306),
    (("board_075",), (0x54CBC,), 306), (("board_083",), (0x54C5C, 0x57134), 303), (("board_085",), (0x3E358,), 65),
    (("board_100",), (0x3BD9C,), 108), (("board_101",), (0x3BDD8,), 108), (("board_102",), (0x3BDC0,), 108),
    (("end_condition_000",), (0x77624,), 243), (("players_000",), (0x799B0,), 244), (("turn_order_000",), (0x7AD68,), 244),
]


def width(text, size):
    """Pixels of one line."""
    w, text = enfont.widths(size), re.sub(r"\[[^\]]*\]", "", text)
    return sum(w.get(c, size - 2) for c in text) - len(re.findall("(?<=[^ ])j", text)) * enfont.KERN_J[size]


def limits(limit, n):
    """The pixel limits of n lines."""
    first, rest = limit if isinstance(limit, tuple) else (limit, limit)
    return [first, *[rest] * (n - 1)]


def greedy(part, size, limit, hyphens=True):
    """[lines]: broken at spaces (and after a dash or, with hyphens, a compound's hyphen, not in Himeji-san, W-Wait or 2-F)
    so each fits limit; a longer word stays whole."""
    out, line = [], ""
    hyphen = r"|(?<=\w{3})-(?!(?:san|ku+n|chan|sama+|sensei|senpai)\b)" if hyphens else ""
    glued = r"Class [A-F]\b[^ ]* *|(?<=[.?!] )I [^ ]+ *"   # "Class / F" and a sentence's "I" left behind read badly
    for word in re.findall(rf"{glued}|[^ ]+?(?:—{hyphen})(?=\w)|[^ ]+ *| +", part):
        if line and width((line + word).rstrip(), size) > limit:
            out.append(line.rstrip())
            line = word.lstrip()
        else:
            line += word
    return [*out, line.rstrip()]


def wrap(text, size, limit):
    """[lines]: each part between [n] in as few lines as limit allows, broken at the narrowest width that keeps that
    number, so no last line is a lone word. "pitch-black" is broken only where that saves a line."""
    if isinstance(limit, tuple):   # the first line is a field of its own
        first, _, rest = text.partition("[n]")
        return [first, *(wrap(rest, size, limit[1]) if rest else [])]
    out = []
    for part in text.split("[n]"):
        whole = greedy(part, size, limit, False)
        rows = len(greedy(part, size, limit))
        hyphens = len(whole) > rows or any(width(s, size) > limit for s in whole)
        out += greedy(part, size, bisect.bisect_left(range(limit), True, key=lambda m: len(greedy(part, size, m, hyphens)) <= rows), hyphens)
    return out


def problems(box, text):
    """Why text does not fit its box, [] if it does."""
    if box not in BOX:
        return []
    size, limit, rows = BOX[box]
    ls = wrap(text, size, limit)
    out = [f"{width(s, size)} px, over the box's {m}: {s}" for s, m in zip(ls, limits(limit, len(ls))) if width(s, size) > m]
    if len(ls) > rows:
        out.append(f"{len(ls)} lines, the box has {rows}")
    return out


def load():
    """{path under script/: entries}"""
    return {p.relative_to(gametext.SCRIPT).as_posix(): json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(gametext.SCRIPT.rglob("*.json"))}


@functools.cache
def chatter_speakers():
    return {e["speaker"] for path, entries in load().items() if path.startswith("sc/") for e in entries if e["box"] == "chatter"}


def boxes(entry):
    """The boxes that draw an entry: board chatter shows a speaker's name too, on a smaller plate."""
    return [entry.get("box")] + ["chatter_name"] * (entry.get("box") == "name" and entry["jp"] in chatter_speakers())


def marker(entry):
    """[id] and filler to the last pixel of the last line of its box."""
    box = entry["box"]
    if box == "system":
        return entry["id"] + " %d" * entry["jp"].count("%d")
    tag = entry["id"].replace("_", ".")   # stays readable in 14 px
    size, limit, rows = BOX[box]
    filler, out = "The quick brown fox jumps over the lazy dog. " * 3, []
    for i, most in enumerate(limits(limit, rows)):
        s = (tag if width(tag, size) < most - 20 else tag[-3:]) + " " if i == 0 else ""
        for c in filler:
            if width(s + c, size) > most - width("|", size):
                break
            s += c
        out.append(s + "|")
    return "[n]".join(out)


def finish(entry, text):
    """An English line as the game stores it: wrapped for its box, and with the last break some strings end in (the game
    counts their rows by it)."""
    if entry["box"] in BOX:
        size, limit, _ = BOX[entry["box"]]
        text = "[n]".join(wrap(text, size, limit))
    return text + "[n]" * (entry["jp"].endswith("[n]") and not text.endswith("[n]"))


def edits(marked=False, override=None, script=None):
    """The edits build.pack() takes, for every line that has English. marked: a marker text in every other line.
    override: {id: text}"""
    script, override = script or load(), override or {}

    def en(e):
        text = override.get(e["id"]) or e["en"] or (marker(e) if marked else "")
        return finish(e, text) if text else e["jp"]

    disc = build.disc(*(build.DATA + n for n in ("sc.cpk", "lt.bin", "pr.bin")), build.EBOOT, gametext.SFO)
    names = {e["jp"]: en(e) for e in script["names.json"]}
    out = {}
    for n, b in cpkx.entries(disc[build.DATA + "sc.cpk"]).items():
        if n != 84:
            msgs = [(names[e["speaker"]] if e["speaker"] else "", en(e)) for e in script[f"sc/sc{n:02d}.json"]]
            out["sc.cpk", n] = gametext.rebuild(b, msgs)

    elf = bytearray(engine.patch(eboot.decrypt(disc[build.EBOOT])))
    slots = {f"sys_{v:06X}": v + gametext.V for v in gametext.SYSTEM}
    for e in script["system.json"]:
        text = en(e).replace("[n]", "\n").encode()
        assert len(text) <= e["max"], f"{e['id']}: {len(text)} bytes, the slot has {e['max']}"
        if e["id"] in slots:
            elf[slots[e["id"]]:slots[e["id"]] + e["max"] + 1] = text.ljust(e["max"] + 1, b"\0")
        else:
            sfo = bytearray(disc[gametext.SFO])
            at, size = gametext.sfo_title(sfo)
            sfo[at:at + size] = text.ljust(size, b"\0")
            out[gametext.SFO, None] = bytes(sfo)
    strings = {e["id"]: (en(e), BOX[e["box"]][0]) for e in script["eboot.json"] if en(e) != e["jp"]}
    for ids, sites, middle in CENTRE:
        if all(i in strings for i in ids):
            x = middle - sum(width(*strings[i]) for i in ids) // 2
            for v in sites:
                assert x >= 0 and elf[v + gametext.V + 3] == 0x34, f"{v:06x}: not ori rt, zero, x"
                struct.pack_into("<H", elf, v + gametext.V, x)
    out |= gfx.edits(elf) | gfx_xmb.edits(gfx.entry(1154))
    out["pr.bin", None] = sysmsg.insert(enfont.insert(disc[build.DATA + "pr.bin"], 14), elf)
    out[build.EBOOT, None] = bytes(elf)

    table, text = [], b""
    base = engine.STRINGS + 4 + 8 * len(script["eboot.json"])
    for e in script["eboot.json"]:
        table += [int(e["ptr"], 16), base + len(text)]
        c = gametext.encode(en(e))
        text += struct.pack(f"<{len(c) + 1}H", *c, gametext.SEP)
    lt = enfont.insert(disc[build.DATA + "lt.bin"][:engine.STRINGS], 18)
    lt += struct.pack(f"<{len(table) + 1}I", len(table) // 2, *table) + text
    assert len(lt) <= engine.LT_SIZE - 16, "the EBOOT strings outgrow lt.bin: raise engine.LT_SIZE"
    out["lt.bin", None] = lt.ljust(engine.LT_SIZE, b"\0")
    return out


def boxes_text(path):
    """id, box, Japanese, English for the skill's boxes.py; a name board chatter shows too has a second row. Stops on English
    wider or longer than its box: boxes.py leaves pixels to us."""
    rows, wrong = [], []
    for entries in load().values():
        for e in entries:
            for box in boxes(e):
                rows.append((e["id"] + "#2" * (box != e["box"]), box,*(re.sub(r"(\[n\])+$", "", e[k]).replace("[n]", "\\n") for k in ("jp", "en"))))
                wrong += [f"{e['id']}: {p}" for p in problems(box, re.sub(r"(\[n\])+$", "", e["en"]))]
    if wrong:
        sys.exit("\n".join(wrong))
    path.write_text("".join("\t".join(r) + "\n" for r in rows), encoding="utf-8", newline="\n")
    return len(rows)


if __name__ == "__main__":
    if sys.argv[1:] != ["boxes"]:
        sys.exit(__doc__)
    out = build.ROOT / "work/boxes_text.tsv"
    out.parent.mkdir(exist_ok=True)
    print(boxes_text(out), "lines", flush=True)
    sys.exit(subprocess.call([sys.executable, "-X", "utf8", build.ROOT / "tools/run_skill.py", "boxes.py", out,
                              build.ROOT / "docs/boxes.tsv", "--root", build.ROOT]))
