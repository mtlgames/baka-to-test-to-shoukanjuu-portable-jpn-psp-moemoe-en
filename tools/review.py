"""Text reviews by the review agent (docs/decisions.md D8), up to 5 at a time.

    python -X utf8 tools/review.py batch b001,b002 b003 ...   # one review per argument -> work/review/b001-b002.md
    python -X utf8 tools/review.py story                      # every chapter without a current verdict -> work/qa/story/reports/CHAPTER.md,
                                                              # its verdict and Minors (docs/polish.md) filed through qa_gate.py"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
AGENT = "claude:claude-opus-5-6:high"
STORY = ROOT / "work/qa/story"
PY = [sys.executable, "-X", "utf8"]


def review(brief, target, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    prompt = (ROOT / brief).read_text(encoding="utf-8") + f"\n# Dispatch\nReview `{target}` in the repo at {ROOT.as_posix()}.\n"
    r = subprocess.run([*PY, f"{SKILL}/scripts/review_agent.py", AGENT, "--out", str(out)], input=prompt, encoding="utf-8", cwd=ROOT, capture_output=True)
    ok = r.returncode == 0 and out.exists()
    print(out.relative_to(ROOT).as_posix(), "ok" if ok else f"FAILED {r.stderr[-300:]}", flush=True)
    return ok


def gate(*args):
    return subprocess.run([*PY, f"{SKILL}/scripts/qa_gate.py", *map(str, args)], cwd=ROOT, encoding="utf-8", capture_output=True)


def main(argv):
    if argv[:1] == ["batch"]:
        jobs = []
        for names in argv[1:]:
            out = f"work/review/{names.replace(',', '-')}.txt"
            subprocess.run([*PY, "tools/batches.py", "pairs", *names.split(","), "--out", out], cwd=ROOT, check=True)
            jobs.append(("docs/reviewer-brief.md", out, (ROOT / out).with_suffix(".md")))
    elif argv == ["story"]:
        subprocess.run([*PY, "tools/batches.py", "chapters"], cwd=ROOT, check=True)
        print(gate("init", STORY / "manifest.tsv", STORY / "chapters", "--glob", "*.txt").stdout)
        todo = gate("todo", STORY / "manifest.tsv", STORY / "verdicts", "--size", 1).stdout
        names = [p.stem for p in sorted((STORY / "chapters").glob("*.txt")) if p.name in todo]
        jobs = [("docs/story-reviewer-brief.md", f"work/qa/story/chapters/{n}.txt", STORY / f"reports/{n}.md") for n in names]
    else:
        sys.exit(__doc__)
    with ThreadPoolExecutor(5) as pool:
        ok = list(pool.map(lambda j: review(*j), jobs))
    if argv == ["story"]:
        for (_, _, out), good in zip(jobs, ok):
            if good:
                r = gate("verdict", out, STORY / f"verdicts/{out.stem}.tsv", "--polish", "docs/polish.md")
                print(out.stem, (r.stdout + r.stderr).strip()[-200:])
    sys.exit(not all(ok))


if __name__ == "__main__":
    main(sys.argv[1:])
