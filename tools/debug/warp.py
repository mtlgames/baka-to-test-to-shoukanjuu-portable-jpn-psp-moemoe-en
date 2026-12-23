"""Debug tool: from a cold boot, land on any scene by name, prove it by RAM flags, shoot it and save a state.

    python -X utf8 tools/debug/warp.py regen [--iso ISO] [--only a,b*] [--jobs 3] [--out work/qa/warp] [--states work/states]
    python -X utf8 tools/debug/warp.py run "ROUTE" [--iso ISO] [--state F] [--expect E] [--out DIR] [--save-state F]
    python -X utf8 tools/debug/warp.py list

regen warps to every row of scenes.tsv and exits 1 if one misses its flags. Each worker cold-boots the ISO once and starts
its scenes from the title screen it reached itself, so nothing comes from an older build. Per scene: OUT/<name>.png (last
frame), OUT/<name>_<label>.png (shot steps), STATES/<name>.ppst.

scenes.tsv columns: name, base, route, expect, note.
  base    title: "press START button" on the title screen; cold: the first frame after boot; board: board:0:0's turn menu
  route   steps joined with ';' (macros in MACROS, symbols in SYMS, both below):
            60 circle          hold keys for N frames ('-' = none)
            tap:KEY[:N]        press KEY 4 frames, then wait N frames (default 30)
            poke:SYM=V         write a RAM value: SYM is a name in SYMS or ADDR.b/.h/.w, V an int or a SYM
            mode:N[:PREV]      switch the main mode (docs/re/debug.md); PREV = the mode it goes back to (default 2)
            until:EXPR:LIMIT[:KEYS]  run until EXPR holds, tapping KEYS (comma list) in turn every 20 frames; fail after LIMIT
            fill:ADDR:N:V      write byte V N times
            hold:SYM=V         write the value again before every step of up to 10 frames, until hold:off
            shot:LABEL         extra screenshot
            film:N:EVERY[:KEY] run N frames, one screenshot every EVERY (movies, credits), tapping KEY before each
            print:SYM          show a RAM value
            msg:N, bg:N        story: message N next; or picture 1000+N as the background, then message 0
            op:HEX             story: go on at the first opcode HEX of the scenario (ffec = movie)
            own:P              board: player P owns every equipment tile
  expect  EXPRs joined with ',': SYM==V, SYM!=V, SYM>=V, SYM<=V. All must hold at the end
"""
import argparse
import base64
import fnmatch
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

sys.path.append(SCRIPTS)
import psp  # noqa: E402

SCENES = Path(__file__).with_name("scenes.tsv")
MODE = 0x089730B4   # u16 current, u16 last run, u16 previous (what a screen returns to)
SYMS = {            # name -> address.size; docs/re/debug.md says what each one is
    "mode": "089730b4.h",
    # title screen
    "title_step": "08b138ec.b", "title_item": "08b138ef.b",
    # story: file to run, and the state of the story player
    "file": "08aeeb7c.h", "story_step": "08aeeb0c.b", "story_sub": "08aeeb73.b", "pc": "08aedeb4.w", "entry": "08aeefec.w", "speed": "08aed079.b",
"typed": "08aedefc.b",
    # game flow (mode 17): step, player character, match, lost/won, free play
    "flow": "08aed0bc.b", "flow2": "08aed0bd.b", "char": "08aed0dd.b", "free": "08aed0de.b", "match": "08aed0df.b",
    "won": "08aeebe1.b",
    # board (mode 19)
    "board": "08aef052.b", "turn": "08aef06a.b", "action": "08aef069.b", "rolled": "08aef064.b", "spin": "08aef055.b", "spot": "08aef699.b","walk": "08aef05d.b",
    "deal": "08aef0c8.b", "map": "08aede50.b", "round": "08aef087.b", "talk": "08b0fea0.b", "talk_pc": "08b0fee4.w", "card": "08aef6a2.b",
"banner": "08b0fe98.b",
    # extras (mode 15)
    "omake_step": "08b12f48.b", "omake_page": "08b12f4d.b",
}


def story(n, *after):
    """Run scenario file n as the game flow does; the flow then ends (step 19: save prompt, title)."""
    # flow step 16 loads the epilogue, file 73: the `ori a0, zero, 0x49` before its call is given another number
    return f"poke:{EPILOGUE}={0x34040000 | int(n)};poke:flow=16;mode:17;until:mode==3:600;until:story_step==7:900"


def unlock():
    """Everything the system save can hold: CGs, files and messages read, sounds, prologue seen, 9 routes cleared, credits seen."""
    return ("fill:08aeba80:14:255;fill:08aebb00:11:255;fill:08aebb20:345:255;fill:08aecc20:116:255;fill:08aece20:2:255;"
            "poke:08aece30.b=1;fill:08aed058:9:1;fill:08aed064:9:1;poke:08aed071.b=1")


def board(char, match=0):
    """Match 0-2 of a character's route, stopped at the player's first turn menu."""
    return (f"poke:flow={6 + 3 * int(match)};poke:char={char};poke:match={match};mode:17;until:mode==19:900;"
            "until:board==4:3000:circle;until:turn==4:3000:circle;60 -")


def land(kind, owner=255):
    """From board:C:0's turn menu: both tiles next to the start become KIND (0 start, 1-4 checkpoint, 5 card, 6 rest,
    7-8 jump, 9 forced move, 10+ equipment), then roll and walk one tile."""
    kind = int(kind)   # a tile is 20 bytes: +0 kind, +2 price, +6 jump target, +7 owner (player), +8 class
    group = 0 if kind == 0 else 1 if kind < 5 else 2 if kind in (7, 8) else 3 if kind > 9 else 4
    tiles = ";".join(f"poke:{a:08x}.b={kind};poke:{a + 6:08x}.b=19;poke:{a + 7:08x}.b={owner};poke:{a + 8:08x}.b={group}"
                     for a in (TILES + 20 * 4, TILES + 20 * 5))
    return f"{tiles};poke:action=0;tap:circle:60;until:walk==2:600;tap:circle:60;until:spin>=1:900:circle;poke:rolled=1;until:spot!=1:900:left,circle"


def talk(char, slot):
    """From a turn menu: replay the turn start with conversation SLOT (0-84) of character CHAR's chatter file (9 = file 83)."""
    # both arguments of the function that starts a conversation (0x0885BD10) become constants, its chance 100 %
    return (f"poke:0885bd18.w={0x34120000 | int(char)};poke:0885bd20.w={0x34110000 | int(slot)};"
            f"poke:{0x0893EAF0 + int(slot):08x}.b=100;poke:round=0;poke:turn=0;until:turn==2:900;until:talk==2:600")


def subjects():
    """From a turn menu: two checkpoints next to the player, and each of the 23 exam subjects on them."""
    tiles = ";".join(f"poke:{a:08x}.b=1;poke:{a + 8:08x}.b=1" for a in (TILES + 20 * 4, TILES + 20 * 5))
    return tiles + "".join(f";poke:08aef08a.b={n};20 -;shot:{n:02d}" for n in range(23))


CODE = 0x2000  # bytecode start in a scenario entry (docs/re/script.md)
TILES = 0x08AEF190
MESSAGES = 0x08947AE0   # records of the 50 system messages (tools/sysmsg.py)
EPILOGUE = "088186a0.w"
MACROS = {"story": story, "unlock": unlock, "board": board, "land": land, "talk": talk, "subjects": subjects}       # name -> function(args) -> route


def sym(s):
    s = SYMS.get(s, s)
    m = re.fullmatch(r"(?:0x)?([0-9a-fA-F]{6,8})(?:\+(\d+))?\.([bhw])", s)
    if not m:
        raise ValueError(f"unknown symbol {s!r}")
    return int(m[1], 16) + int(m[2] or 0), {"b": 1, "h": 2, "w": 4}[m[3]]


class Miss(Exception):
    pass


class Drive:
    def __init__(self, iso, out, state=None):
        self.out = os.path.abspath(out)
        self.r = psp.Run(psp.find_emu(None), os.path.abspath(iso), self.out, state=state)
        self.f, self.held, self.sc = 0, [], None

    def load(self, state):
        # a save or install written by the scene before would change this one (it is this worker's own memory stick)
        shutil.rmtree(os.path.join(self.r.ms, "PSP", "SAVEDATA"), ignore_errors=True)
        self.r.ws.call("game.state.load", path=os.path.abspath(state), wait=True)
        self.r.base = self.r.ws.call("cpu.status")["us"]
        self.f, self.held, self.sc = 0, [], None
        self.r.press(set())

    def get(self, s):
        a, n = sym(s)
        return int.from_bytes(self.r.ws.mem(a, n), "little")

    def write(self, addr, data):
        self.r.ws.call("memory.write", address=addr, base64=base64.b64encode(data).decode())

    def put(self, s, v):
        a, n = sym(s)
        self.write(a, (v & (1 << 8 * n) - 1).to_bytes(n, "little"))

    def value(self, v):
        try:
            return int(v, 0)
        except ValueError:
            return self.get(v)

    def run(self, n):
        while n > 0:
            for s, v in self.held:
                self.put(s, v)
            k = min(n, 10) if self.held else n
            self.f += k
            n -= k
            self.r.run_to(self.f)

    def tap(self, key, after=30):
        self.r.press({key})
        self.run(4)
        self.r.press(set())
        self.run(after)

    def holds(self, expr):
        m = re.fullmatch(r"(.+?)(==|!=|>=|<=)(.+)", expr.strip())
        a, b = self.get(m[1]), self.value(m[3])
        return {"==": a == b, "!=": a != b, ">=": a >= b, "<=": a <= b}[m[2]]

    def shot(self, name):
        self.r.shot(name)

    def step(self, s, name):
        op, _, arg = s.partition(":")
        if op in MACROS:
            for t in steps(MACROS[op](*arg.split(":")) if arg else MACROS[op]()):
                self.step(t, name)
        elif op == "tap":
            key, _, n = arg.partition(":")
            self.tap(key, int(n or 30))
        elif op == "poke":
            k, v = arg.split("=")
            self.put(k, self.value(v))
        elif op == "fill":
            addr, n, v = arg.split(":")
            self.write(int(addr, 16), bytes([int(v, 0)]) * int(n, 0))
        elif op == "hold":
            if arg == "off":
                self.held = []
            else:
                k, v = arg.split("=")
                self.held.append((k, self.value(v)))
        elif op == "mode":
            n, _, prev = arg.partition(":")
            self.write(MODE, struct.pack("<3H", int(n), self.get("mode"), int(prev or 2)))
            self.sc = None
        elif op == "until":
            expr, limit, *keys = arg.split(":")
            keys = keys[0].split(",") if keys else []
            end, i = self.f + int(limit), 0
            while not self.holds(expr):
                if self.f >= end:
                    raise Miss(f"{s}: not reached, {expr.split('=')[0]} = {self.get(re.split('[=!<>]', expr)[0]):#x}, mode {self.get('mode')}")
                if keys:
                    self.tap(keys[i % len(keys)], 16)
                    i += 1
                else:
                    self.run(10)
        elif op == "shot":
            self.shot(f"{name}_{arg}.png")
        elif op == "msg":
            self.message(int(arg))
        elif op == "bg":
            self.script(struct.pack("<6H", 0xFF33, 1, int(arg), 0xFF32, 0, 255))
        elif op == "own":
            for i in range(44):
                if self.get(f"{TILES + 20 * i + 8:08x}.b") == 3:
                    self.put(f"{TILES + 20 * i + 7:08x}.b", int(arg))
        elif op == "op":
            base, code, offs = self.scenario()
            at = [i for i in range(offs[0], len(code) - 1, 2) if code[i:i + 2] == int(arg, 16).to_bytes(2, "little")]
            if not at:
                raise Miss(f"{s}: opcode not in this scenario")
            self.step("until:typed==1:1200", "")
            self.put("pc", base + at[0])
            self.tap("circle", 10)
        elif op == "film":
            n, every, *key = arg.split(":")
            for _ in range(0, int(n), int(every)):
                if key:
                    self.tap(key[0], 4)
                self.run(int(every))
                self.shot(f"{name}_f{self.f:06d}.png")
        elif op == "print":
            print(f"  f{self.f} {arg} = {self.get(arg):#x}", flush=True)
        else:
            n, keys = s.split(None, 1)
            self.r.press(set() if keys == "-" else set(keys.split("+")))
            self.run(int(n))
            self.r.press(set())

    def scenario(self):
        """(address of the running scenario's bytecode, its bytes, message offsets), from RAM so any build works."""
        if not self.sc:
            entry = self.get("entry")
            n = int.from_bytes(self.r.ws.mem(entry + 0x84, 4), "little")
            offs = struct.unpack(f"<{n}I", self.r.ws.mem(entry + 0x90, 4 * n))
            self.sc = entry + CODE, self.r.ws.mem(entry + CODE, offs[-1] + 0x400), offs
        return self.sc

    def message(self, n):
        """From a message that waits for the button: show message N of the same scenario next. The game goes on behind
        the page end (FFFB) it waits at, so message N is copied there: the box is cleared and drawn as always."""
        self.script(b"", n)

    def script(self, before, n=0):
        """message(n), with other bytecode run first."""
        base, code, offs = self.scenario()
        self.step("until:typed==1:1200", "")
        end = next(i for i in range(offs[n], len(code), 2) if code[i:i + 2] in (b"\xfb\xff", b"\xfd\xff"))
        pc = self.get("pc")
        here = struct.unpack("<512H", self.r.ws.mem(pc, 1024)).index(0xFFFB)
        self.write(pc + 2 * here + 2, before + code[offs[n]:end] + b"\xfb\xff" + b"\xff\xff" * 4)
        self.tap("circle", 10)
        self.step("until:typed==1:600", "")
        self.run(4)

    def route(self, route, name):
        for s in steps(route):
            self.step(s, name)

    def close(self):
        self.r.close()


def steps(route):
    return [s.strip() for s in route.split(";") if s.strip()]


def to_title(d):
    d.route("until:mode==1:2000;until:mode==2:4000:start;until:title_step==6:4000:start;60 -", "title")


def load_scenes(path=SCENES):
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line and not line.startswith("#"):
            row = line.split("\t")
            assert len(row) == 5, f"{path.name}:{n}: {len(row)} columns, not 5"
            rows.append(dict(zip(("name", "base", "route", "expect", "note"), row)))
    names = [r["name"] for r in rows]
    assert len(set(names)) == len(names), "scene name used twice"
    return rows


def base_state(d, base, states):
    """State file of a base; the board one is made on first use, from this worker's own title."""
    if base not in states:
        d.load(states["title"])
        d.route("poke:speed=3;board:0:0", base)
        states[base] = states["title"].replace("title", base)
        d.r.save_state(states[base])
    return states[base]


def warp(d, row, states):
    for f in Path(d.out).glob(row["name"] + "_f*.png"):   # frame numbers differ from run to run: an older run's shots would stay
        f.unlink()
    d.load(base_state(d, row["base"], states))
    d.route(row["route"], row["name"])
    d.shot(row["name"] + ".png")
    bad = [e for e in row["expect"].split(",") if e and not d.holds(e)]
    if bad:
        raise Miss("expect " + ", ".join(f"{e} (is {d.get(re.split('[=!<>]', e)[0]):#x})" for e in bad))


# EBOOT strings: table -> (address of its pointers, entries, route to a screen that draws an entry of it, from the title or,
# for board text, from board:0:0). The viewer points the whole table at one string, so that string is what the box shows.
TEXTS = {
    "board": (0x0895B108, 129, "poke:card=0;tap:down:30;tap:circle:60"),
    "tile": (0x0895B30C, 10, "tap:down:20;tap:down:20;tap:circle:60"),
    "card": (0x0895B334, 36,"poke:card=0;tap:down:30;tap:circle:60"),
    "effect": (0x0895B3C4, 34, "poke:card=0;tap:down:30;tap:circle:60"),
    "album": (0x0895B650, 21, "unlock;mode:15;until:omake_step==3:600;60 -;tap:circle:120"),
    "sound": (0x0895B6D8, 11, "unlock;mode:15;until:omake_step==3:600;60 -;tap:right:60;tap:circle:120"),
    "scene": (0x0895B6A8, 12, "unlock;mode:15;until:omake_step==3:600;60 -;tap:left:60;tap:left:60;tap:circle:120"),
    "stage": (0x0895B70C, 9, "mode:21;300 -;tap:circle:60;tap:circle:120;tap:down;tap:circle:120;tap:circle:120"),
    "profile": (0x0895B738, 9, "unlock;mode:20;300 -"),
}


def view(d, unit, states):
    """Show every string of one unit in the game's own box: story:FILE (0-73), talk:CHAR (0-9), text:TABLE. One screenshot
    per page. Returns the script/ ids shown."""
    kind, _, arg = unit.partition(":")
    seen = []
    if kind == "story":
        d.load(states["title"])
        d.route(f"poke:speed=3;story:{arg};until:typed==1:1800", unit)
        for i in range(len(d.scenario()[2])):
            d.message(i)
            d.shot(f"story_{int(arg):02d}_{i:03d}.png")
            seen.append(f"s{int(arg):02d}_{i:03d}")
        return seen
    if kind == "msg":   # the prompt of mode 12 is record 24: it gets the bytes of each other one
        for i in range(10 * int(arg), 10 * int(arg) + 10):
            d.load(states["title"])
            d.write(MESSAGES + 40 * 24, d.r.ws.mem(MESSAGES + 40 * i, 40))
            d.route("mode:12;300 -", unit)
            d.shot(f"msg_{i:02d}.png")
            seen.append(f"msg_{i:02d}")
        return seen
    table, n, route = TEXTS[arg] if kind == "text" else (0, 85, "")
    board = kind == "talk" or arg in ("board", "tile", "card", "effect")
    for i in range(n):
        d.load(base_state(d, "board" if board else "title", states))
        if kind == "text":
            ptr = d.r.ws.mem(table + 4 * i, 4)
            d.write(table, ptr * n)
            d.route(route, unit)
            d.shot(f"{arg}_{i:03d}.png")
            seen.append(f"{arg}_{i:03d}")
        else:
            d.route(talk(arg, i), unit)
            code = struct.unpack("<1024H", d.r.ws.mem(d.get("talk_pc"), 2048))
            if code[0] in (0xFFF7, 0xFFFF):   # unused slot
                continue
            pages = code[:code.index(0xFFFD)].count(0xFFF0)
            for p in range(pages):
                if p:
                    d.tap("circle", 20)
                end = d.f + 600
                while d.get(f"{d.get('talk_pc'):08x}.h") not in (0xFFFB, 0xFFFD):   # page typed out, waits for the button
                    if d.f > end:
                        raise Miss(f"talk {arg} slot {i}: page {p} never ends")
                    d.run(10)
                d.run(4)
                d.shot(f"talk_{arg}_{i:02d}_{p}.png")
            seen += [f"s{74 + int(arg)}_{code[j + 1]:03d}" for j in range(code.index(0xFFFD)) if code[j] == 0xFFF0]
    return seen


def worker(a):
    """Warp to the scenes named on stdin, one line of result each."""
    rows = {r["name"]: r for r in load_scenes()}
    d = Drive(a.iso, os.path.join(a.out, f"w{a.worker}"))
    d.out = d.r.out = os.path.abspath(a.out)
    title = os.path.join(a.out, f"w{a.worker}", "title.ppst")
    cold = title.replace("title", "cold")
    try:
        d.r.save_state(cold)
        to_title(d)
        d.r.save_state(title)
        states = {"title": title, "cold": cold}
        for name in sys.stdin.read().split():
            t = time.time()
            try:
                if ":" in name:
                    seen = view(d, name, states)
                    Path(a.out, f"shown_{name.replace(':', '_')}.txt").write_text("\n".join(seen) + "\n")   # tools/tour.py cover
                    print(f"ok\t{name}\t{len(seen)} strings, {time.time() - t:.0f} s", flush=True)
                    continue
                warp(d, rows[name], states)
                if a.states:
                    d.r.save_state(os.path.abspath(os.path.join(a.states, name + ".ppst")))
                print(f"ok\t{name}\t{d.f} frames, {time.time() - t:.0f} s", flush=True)
            except Miss as e:
                print(f"MISS\t{name}\t{e}", flush=True)
    finally:
        d.close()


def regen(a):
    if a.cmd == "view":
        names = [f"story:{i}" for i in range(74)] + [f"talk:{i}" for i in range(10)] + [f"text:{t}" for t in TEXTS] + [f"msg:{i}" for i in range(5)]
    else:
        names = [r["name"] for r in load_scenes()]
    if a.only:
        names = [n for n in names if any(fnmatch.fnmatch(n, p) for p in a.only.split(","))]
    if not names:
        sys.exit("nothing matches --only")
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.states, exist_ok=True)
    left, done = names, {}
    for attempt in range(2):   # a second round for scenes a worker lost (emulator crash, slot timeout) or missed
        jobs = [left[i::a.jobs] for i in range(min(a.jobs, len(left)))]
        ps = []
        for i, job in enumerate(jobs):
            p = subprocess.Popen([sys.executable, "-X", "utf8", __file__, "worker", "--iso", a.iso, "--out", a.out,
                                  "--states", a.states, "--worker", str(i)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            p.stdin.write("\n".join(job))
            p.stdin.close()
            ps.append(p)
        for p in ps:
            for line in p.stdout:
                part = line.rstrip("\n").split("\t")
                if len(part) == 3:
                    done[part[1]] = (part[0], part[2])
                    if part[0] != "ok" or a.verbose:
                        print(line.rstrip(), flush=True)
            p.wait()
        left = [n for n in names if done.get(n, ("",))[0] != "ok"]
        if not left:
            break
    for n in left:
        print("FAIL", n, *done.get(n, ("no result: worker died",)))
    print(f"{len(names) - len(left)} of {len(names)} {'units shown' if a.cmd == 'view' else 'scenes reached'}; shots in {a.out}")
    sys.exit(1 if left else 0)


def main():
    from build import ROM
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("regen", "run", "view", "list", "worker"))
    ap.add_argument("route", nargs="?", default="")
    ap.add_argument("--iso", default=str(ROM))
    ap.add_argument("--only")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--out", help="default work/qa/warp (view: work/qa/view)")
    ap.add_argument("--states", default=str(ROOT / "work/states"))
    ap.add_argument("--state")
    ap.add_argument("--cold", action="store_true", help="run: start at the first frame, not at the title")
    ap.add_argument("--save-state")
    ap.add_argument("--expect", default="")
    ap.add_argument("--worker", type=int, default=0)
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_intermixed_args()
    if a.cmd == "list":
        for r in load_scenes():
            print(r["name"], "-", r["note"])
    elif a.cmd == "worker":
        worker(a)
    elif a.cmd in ("regen", "view"):
        a.out = a.out or str(ROOT / "work/qa" / ("view" if a.cmd == "view" else "warp"))
        regen(a)
    else:
        d = Drive(a.iso, a.out or str(ROOT / "work/qa/warp"), a.state and os.path.abspath(a.state))
        try:
            if not a.state and not a.cold:
                to_title(d)
            d.route(a.route, "run")
            d.shot("run.png")
            print("mode", d.get("mode"), "frame", d.f, *(f"{e}: {d.holds(e)}" for e in a.expect.split(",") if e))
            if a.save_state:
                d.r.save_state(os.path.abspath(a.save_state))
        except Miss as e:
            d.shot("run.png")
            sys.exit(f"MISS {e}")
        finally:
            d.close()


if __name__ == "__main__":
    main()
