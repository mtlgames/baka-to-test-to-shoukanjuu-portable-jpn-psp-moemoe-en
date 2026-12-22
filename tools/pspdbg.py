"""RE helper: play a route headless, then dump user RAM and/or log who reads or writes an address.

    python -X utf8 tools/pspdbg.py ISO --out DIR [--state F] [--route-str "..."] [--dump] [--save-state F]
                                   [--watch ADDR:SIZE[:rw]] [--hits N] [--after "ROUTE"]

--dump writes DIR/ram.bin (0x08800000..0x0A000000) after the route. --watch arms a memory breakpoint after the route,
plays --after (default 120 idle frames) and prints pc, ra and a0-a3 of the first N distinct pcs that touch the range.
psp.Run waits for one of the machine-wide emulator slots. Our module's code is at RAM 0x08804000 + vaddr."""
import argparse
import os
import sys

from skill import SCRIPTS

sys.path.append(SCRIPTS)
import psp  # noqa: E402

RAM, RAM_SIZE = 0x08800000, 0x01800000


def play(r, route, t):
    for frames, keys in psp.parse_route(route) if route else []:
        r.press(keys)
        t += frames
        r.run_to(t)
    r.press(set())
    return t


def regs(ws):
    out = {}
    for cat in ws.call("cpu.getAllRegs")["categories"]:
        if cat["id"] == 0:
            out = dict(zip(cat["registerNames"], cat["uintValues"]))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iso")
    ap.add_argument("--out", required=True)
    ap.add_argument("--state")
    ap.add_argument("--route-str", default="")
    ap.add_argument("--dump", action="store_true")
    ap.add_argument("--save-state")
    ap.add_argument("--watch")
    ap.add_argument("--hits", type=int, default=8)
    ap.add_argument("--after", default="120 -")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    r = psp.Run(psp.find_emu(None), os.path.abspath(a.iso), out, state=a.state, memstick=os.path.join(out, "memstick"))
    try:
        t = play(r, a.route_str, 0)
        r.shot("route.png")
        if a.save_state:
            r.save_state(os.path.abspath(a.save_state))
        if a.dump:
            with open(os.path.join(out, "ram.bin"), "wb") as f:
                for o in range(0, RAM_SIZE, 0x100000):
                    f.write(r.ws.mem(RAM + o, 0x100000))
        if a.watch:
            addr, size, *rw = a.watch.split(":")
            mode = rw[0] if rw else "rw"
            bp = dict(address=int(addr, 0), size=int(size, 0))
            r.ws.call("memory.breakpoint.add", **bp, enabled=True, log=False, read="r" in mode, write="w" in mode, change=False)
            seen, tries = set(), 0
            for frames, keys in psp.parse_route(a.after):
                r.press(keys)
                t += frames
                while len(seen) < a.hits and tries < 400:
                    tries += 1
                    target = r.base + round(t * psp.FRAME_US)
                    r.ws.call("cpu.runUntilTime", us=target)
                    r.wait_stop(target)
                    if r.ws.call("cpu.status")["us"] >= target - 100:
                        break
                    g = regs(r.ws)
                    if g["pc"] not in seen:
                        seen.add(g["pc"])
                        print(f"frame {r.frame()} " + " ".join(f"{k}={g[k]:08x}" for k in ("pc", "ra", "a0", "a1", "a2", "a3", "sp")),
                              f"(vaddr {g['pc'] - 0x08804000:06x}, from {g['ra'] - 0x08804000:06x})", flush=True)
            r.ws.call("memory.breakpoint.remove", **bp)
            r.shot("after.png")
    finally:
        r.close()


if __name__ == "__main__":
    main()
