"""The one-command check (the pre-commit hook runs it): every test in tests/, plus the text lint once script/ exists."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]

steps = [PY + ["-m", "pytest", "-q", "tests"]]
if (ROOT / "script").is_dir():
    steps.append(PY + ["tools/batches.py", "check"])
sys.exit(max(subprocess.run(s, cwd=ROOT).returncode for s in steps))
