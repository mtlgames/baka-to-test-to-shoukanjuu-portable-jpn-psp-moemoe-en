"""The dump is the disc every address in docs/re/ was read from."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build  # noqa: E402


@pytest.mark.skipif(not build.ROM.is_file(), reason="no dump in rom/")
def test_disc_id():
    with open(build.ROM, "rb") as f:
        f.seek(29 * 2048)  # /UMD_DATA.BIN
        assert f.read(10) == b"NPJH-50680"
