"""The one-command check (the pre-commit hook runs it): every test in tests/, plus the text lint and the box gate. Four steps at a time;
only what failed is printed in full."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]


def run(step):
    r = subprocess.run(PY + step, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    lines = (r.stdout + r.stderr).strip().splitlines()
    print(f"{step[-1]}: " + ("\n".join(lines) + f"\nexit {r.returncode}" if r.returncode else lines[-1]), flush=True)
    return r.returncode


tests = sorted((ROOT / "tests").glob("test_*.py"))
assert tests
steps = [["tools/batches.py", "lint"], ["tools/english.py", "boxes"]] + [["-m", "pytest", "-q", f.relative_to(ROOT).as_posix()] for f in tests]
with ThreadPoolExecutor(4) as pool:
    sys.exit(int(any(list(pool.map(run, steps)))))
