"""QA tour (phase 8): every scene and every string of a build as contact sheets, for the skill's qa_gate.py and vqa.py.

    python -X utf8 tools/tour.py run [--jp] [--only "board_*,story:5"] [--jobs 6]   # shots: work/qa/tour/{en,jp}/{scene,view}
    python -X utf8 tools/tour.py sheets [--only "opt*,story_05*"]                   # work/qa/tour/sheets, twins in sheets_jp
    python -X utf8 tools/tour.py cover                                              # strings no run showed: textcover.py

run is debug/warp.py: scenes of scenes.tsv (regen) and the string viewer (view); names with ':' are viewer units. The
original (--jp) needs one run only, without the dialogue: its text was reviewed against the Japanese in phase 6.
A sheet holds the shots of one group (GROUPS, first match wins); the English and the Japanese one have the same name and
the same frames. Frames of a film that hardly differ from the one before are left out.
"""
import argparse
import fnmatch
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TOUR = ROOT / "work/qa/tour"
COVER = ROOT / "work/qa/cover"
FULL = (0, 0, 480, 272)
# shot name pattern, group (regex groups of the pattern may be used), crop, zoom, columns, rows
GROUPS = [
    (r"story_(\d\d)_\d{3}", r"story_\1", (14, 156, 466, 270), 2, 2, 8),
    (r"talk_(\d)_.*", r"talk_\1", (0, 60, 480, 272), 2, 2, 4),
    (r"board_\d{3}", None, None, 0, 0, 0),            # strings forced into a card window: proof of glyphs, not of layout
    (r"(card|effect)_\d{3}", r"text_\1", (84, 36, 396, 186), 2, 2, 5),
    (r"tile_\d{3}", "text_tile", (160, 16, 324, 90), 3, 2, 5),
    (r"(album|scene|sound)_\d{3}", r"text_\1", (80, 90, 480, 272), 2, 2, 5),
    (r"stage_\d{3}", "text_stage", FULL, 2, 2, 3),
    (r"profile_\d{3}", "text_profile", (270, 40, 470, 262), 2, 3, 3),
    (r"msg_\d\d", "text_msg", (80, 90, 400, 180), 2, 2, 8),
    (r"story_\d\d", None, None, 0, 0, 0),             # the first message again
    (r"(film_\w+?|boot|credits|prologue_movie|title_install)(_f\d+)?", r"\1", FULL, 1, 2, 6),
    (r"subjects_\d\d", "subjects", (270, 150, 400, 236), 3, 4, 6),
    (r"match_\d_\d", "match",FULL, 1, 2, 6),
    (r"card_\d\d_text", "card_text", (84, 36, 396, 250), 2, 2, 4),
    (r"card_\d\d.*", "card_use", FULL, 1, 2, 6),
    (r"(board|extras|free|profile|options|save|load|story|prompt|title|cg).*", r"\1", FULL, 2, 1, 3),
    (r".*", "other", FULL, 2, 1, 3),
]


def warp(cmd, out, a, only):
    args = [sys.executable, "-X", "utf8", str(ROOT / "tools/debug/warp.py"), cmd, "--jobs", str(a.jobs), "--out", str(out),
            "--states", str(ROOT / "work/states" / ("jp" if a.jp else "scenes") if cmd == "regen" else ROOT / "work/states/view")]
    if not a.jp:
        args += ["--iso", str(ROOT / "build/bakatest_en.iso")]
    return subprocess.run(args + (["--only", only] if only else [])).returncode


def run(a):
    base = TOUR / ("jp" if a.jp else "en")
    parts = a.only.split(",") if a.only else []
    scenes, units = [p for p in parts if ":" not in p], [p for p in parts if ":" in p]
    bad = 0
    if scenes or not parts:
        bad |= warp("regen", base / "scene", a, ",".join(scenes))
    if units or not parts:
        bad |= warp("view", base / "view", a, ",".join(units) or ("text:*,msg:*" if a.jp else ""))
    return bad


def changed(a, b, limit=0.02):
    return (np.abs(np.asarray(a, int) - np.asarray(b, int)).max(2) > 24).mean() > limit


def compose(shots, crop, zoom, cols):
    w, h = (crop[2] - crop[0]) * zoom, (crop[3] - crop[1]) * zoom
    rows = -(-len(shots) // cols)
    page = Image.new("RGB", (cols * (w + 4) - 4, rows * (h + 4) - 4), (64, 0, 64))
    for i, p in enumerate(shots):
        if p.exists():
            page.paste(Image.open(p).convert("RGB").crop(crop).resize((w, h), 0), (i % cols * (w + 4), i // cols * (h + 4)))
    return page


def sheets(a):
    groups = {}
    for p in sorted([*(TOUR / "en/scene").glob("*.png"), *(TOUR / "en/view").glob("*.png")]):
        if re.fullmatch(r"card_\d\d", p.stem):   # the status tag of the player's panel, too small to read in card_use
            groups.setdefault("card_tags", (((395, 40, 480, 70), 4, 3, 6), []))[1].append(p)
        for pat, name, *how in GROUPS:
            m = re.fullmatch(pat, p.stem)
            if m:
                if name:
                    groups.setdefault(m.expand(name), (how, []))[1].append(p)
                break
    out, twins = TOUR / "sheets", TOUR / "sheets_jp"
    out.mkdir(exist_ok=True)
    twins.mkdir(exist_ok=True)
    index = []
    for name, ((crop, zoom, cols, rows), shots) in sorted(groups.items()):
        if a.only and not any(fnmatch.fnmatch(name, o) for o in a.only.split(",")):
            continue
        if name.startswith("talk_"):   # a page shows the bubble before it too: the last page and every other one before it
            last = {}
            for p in shots:
                last[p.stem.rsplit("_", 1)[0]] = int(p.stem.rsplit("_", 1)[1])
            shots = [p for p in shots if (last[p.stem.rsplit("_", 1)[0]] - int(p.stem.rsplit("_", 1)[1])) % 2 == 0]
        kept, before = [], None
        for p in shots:
            if re.search(r"_f\d{6}$", p.stem):
                now = Image.open(p).convert("RGB")
                if before is not None and not changed(now, before):
                    continue
                before = now
            kept.append(p)
        for f in [*out.glob(f"{name}__*.png"), *twins.glob(f"{name}__*.png")]:
            f.unlink()
        n = cols * rows
        for k in range(0, len(kept), n):
            part = kept[k:k + n]
            sheet = f"{name}__{k // n:02d}"
            compose(part, crop, zoom, cols).save(out / f"{sheet}.png")
            jp = [TOUR / "jp" / p.relative_to(TOUR / "en") for p in part]
            if any(p.exists() for p in jp):
                compose(jp, crop, zoom, cols).save(twins / f"{sheet}.png")
            index.append(f"{sheet}\t{' '.join(p.stem for p in part)}")
    (TOUR / ("sheets.txt" if not a.only else "sheets_part.txt")).write_text("\n".join(index) + "\n", encoding="utf-8")
    print(len(index), "sheets in", out)
    return 0


def cover(a):
    """Ids a viewer unit reported, the speakers of the story messages shown, and what scenes show (SCENES), against script/."""
    entries = []
    for f in [*sorted((ROOT / "script/sc").glob("*.json")), *(ROOT / "script" / f"{n}.json" for n in ("names", "eboot", "system"))]:
        entries += json.loads(f.read_text(encoding="utf-8"))
    number = {e["id"]: i for i, e in enumerate(entries)}
    name = {e["jp"]: e["id"] for e in entries if e["id"].startswith("name_")}
    speaker = {e["id"]: name.get(e.get("speaker")) for e in entries}
    shown = set()
    for f in (TOUR / "en/view").glob("shown_*.txt"):
        shown |= {i for i in f.read_text().split() if i in number}
    shown |= {speaker[i] for i in shown if speaker.get(i)}
    single = {"players_000": "free", "end_condition_000": "free_rules", "turn_order_000": "turn_order"}
    shown |= {i for i, scene in single.items() if (TOUR / f"en/scene/{scene}.png").exists()}
    (COVER / "tour").mkdir(parents=True, exist_ok=True)
    (COVER / "strings.tsv").write_text("".join(f"{i}\t{n:X}\n" for i, n in number.items()))
    (COVER / "tour/log.txt").write_text("".join(f"TEXT {number[i]:X}\n" for i in sorted(shown)))
    return subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/run_skill.py"), "textcover.py", str(COVER),
                           str(COVER / "strings.tsv"), "--waive", str(ROOT / "docs/text_unshown.tsv")]).returncode


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("run", "sheets", "cover"))
    ap.add_argument("--jp", action="store_true", help="run: the original disc")
    ap.add_argument("--only")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()
    sys.exit({"run": run, "sheets": sheets, "cover": cover}[a.cmd](a))
