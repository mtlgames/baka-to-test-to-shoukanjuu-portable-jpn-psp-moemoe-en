"""Build build/bakatest_en.iso from the clean dump. Refuses any dump that isn't the one in rom.sha1.

    python -X utf8 tools/build.py

shortcut: copies the disc unchanged, replace with the real unpack/repack in phase 3."""
import shutil
from pathlib import Path

import check_rom

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Baka_to_Test_to_Shoukanjuu_Portable_JPN_PSP-MOEMOE.iso"
OUT = ROOT / "build/bakatest_en.iso"


def build():
    check_rom.check()
    OUT.parent.mkdir(exist_ok=True)
    shutil.copyfile(ROM, OUT)
    print(f"built {OUT.relative_to(ROOT).as_posix()} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    build()
