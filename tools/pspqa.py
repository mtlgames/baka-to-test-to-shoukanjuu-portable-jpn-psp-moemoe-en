"""Human QA on PSP: the skill's humanqa.py needs Lua, which PPSSPP lacks, so F2 (PPSSPP's quick save) files a report.

    python -X utf8 tools/pspqa.py play [ISO] [--state FILE.ppst]   open the game window on a copy of the build
    python -X utf8 tools/pspqa.py watch                            print one line per F2 press until the window closes

A report is work/qa/human/NNN/: state.ppst (emu.py --state-in), shot.jpg, build.txt (SHA-1 of the ISO played).
`watch` may be stopped and started again: it files the last press of each slot it missed."""
import argparse, hashlib, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'tools'))
from skill import SKILL  # noqa: E402

EMU = ROOT / 'tools/ppsspp/PPSSPPWindows64.exe'
STATES = ROOT / 'tools/ppsspp/memstick/PSP/PPSSPP_STATE'
OUT = ROOT / 'work/qa/human'
COPY = ROOT / 'build/human.iso'   # the emulator locks its ISO, and fixes are built while the user plays


def collect(states, out, now=None):
    """File every quick save that no report holds yet; return the new report folders."""
    now = now or time.time()
    filed = {p.stat().st_mtime_ns for p in out.glob('*/state.ppst')}
    new = []
    for s in sorted(states.glob('*.ppst'), key=lambda p: p.stat().st_mtime_ns):
        t = s.stat()
        if '.undo' in s.name or t.st_mtime_ns in filed or now - t.st_mtime < 2:   # 2 s: still being written
            continue
        n = max((int(p.name) for p in out.glob('[0-9]*')), default=0) + 1
        d = out / f'{n:03d}'
        d.mkdir(parents=True)
        shutil.copy2(s, d / 'state.ppst')   # copy2 keeps the mtime, which marks the press as filed
        if s.with_suffix('.jpg').exists():
            shutil.copy2(s.with_suffix('.jpg'), d / 'shot.jpg')
        if (out / 'build.txt').exists():
            shutil.copy2(out / 'build.txt', d / 'build.txt')
        new.append(d)
    return new


def running():
    pid = (OUT / 'pid').read_text()
    return pid in subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True, text=True).stdout


def play(iso, state):
    if (OUT / 'pid').exists() and running():
        sys.exit('a session is already open: close its window first')
    OUT.mkdir(parents=True, exist_ok=True)
    collect(STATES, OUT)   # with the build it was made on
    shutil.copyfile(iso, COPY)
    with open(COPY, 'rb') as f:
        sha = hashlib.file_digest(f, 'sha1').hexdigest()
    (OUT / 'build.txt').write_text(sha + '\n')
    cmd = [str(EMU), f'--appendconfig={Path(SKILL) / "assets/ppsspp-hw.ini"}', str(COPY)]
    if state:
        cmd.append(f'--state={Path(state).resolve()}')
    p = subprocess.Popen(cmd, creationflags=subprocess.DETACHED_PROCESS, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    (OUT / 'pid').write_text(str(p.pid))
    print(f'pid {p.pid}  build {sha}')


def watch():
    alive = True
    while alive:
        alive = running()
        if not alive:
            time.sleep(2)   # a press just before closing
        for d in collect(STATES, OUT):
            print(f'REPORT {d.relative_to(ROOT).as_posix()}', flush=True)
        time.sleep(1)
    print('ENDED: the game window is closed', flush=True)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('play')
    p.add_argument('iso', nargs='?', default=ROOT / 'build/bakatest_en.iso')
    p.add_argument('--state')
    sub.add_parser('watch')
    a = ap.parse_args()
    play(a.iso, a.state) if a.cmd == 'play' else watch()
