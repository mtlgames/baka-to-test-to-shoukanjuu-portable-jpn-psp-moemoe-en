"""scenes.tsv parses: every row's base, macros, symbols and flags exist (no emulator needed)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tools/debug")]
import warp  # noqa: E402


def test_scenes_parse():
    rows = warp.load_scenes()
    for r in rows:
        assert r["base"] in ("title", "cold", "board"), r["name"]
        for e in r["expect"].split(","):
            warp.sym(warp.re.split("[=!<>]", e)[0])
        for s in warp.steps(r["route"]):
            op, _, arg = s.partition(":")
            if op in warp.MACROS:
                warp.MACROS[op](*(arg.split(":") if arg else []))
            elif op == "poke":
                warp.sym(arg.split("=")[0])
    names = {r["name"] for r in rows}
    assert {f"story_{n:02d}" for n in range(74)} <= names
    assert {f"match_{c}_{m}" for c in range(9) for m in range(3)} <= names
