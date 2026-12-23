"""The three movies in English (docs/re/graphics.md M1-M3): frames redrawn, then encoded back into the original container.

    python -X utf8 tools/gfx_movies.py [op ed MOV_PR]       # -> work/movies/en/NAME.pmf, for those whose inputs changed
    python -X utf8 tools/gfx_movies.py sheet NAME OUT.png FROM TO STEP [COLS]   # frames of the English movie

The build takes them through movie(), which draws what is missing or out of date (a minute or two each). They hold the game's own
footage, so they stay out of git. MOV_PR: gfx/movies/pr.txt; ed: gfx/movies/ed.tsv; op: tools/gfx_op.py."""
import functools
import hashlib
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw

import build
import gfx
import pmf

ROOT = gfx.ROOT
TEXT, WORK = ROOT / "gfx/movies", ROOT / "work/movies"
W, H, SS = 480, 272, 4
INPUTS = {"MOV_PR": ["gfx/movies/pr.txt", "fonts/serif.ttf"], "ed": ["gfx/movies/ed.tsv", "fonts/ui-bold.ttf"],
          "op": ["tools/gfx_op.py", "tools/gfx_xmb.py", "tools/gfx_styles.py", "fonts/ui-black.ttf", "fonts/logo.ttf"]}


def decode(src):
    """(frames, h, w, RGB), read only."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3)


def original(name):
    path = f"{build.DATA}{name}.pmf"
    f = WORK / f"{name}.pmf"
    if not f.is_file():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(build.disc(path)[path])
    return f


def shifted(canvas, top):
    """H rows of a canvas drawn at SS times the height, from fractional row `top`, averaged down."""
    y0 = round(top * SS)
    out = np.zeros((H * SS, *canvas.shape[1:]), np.float32)
    a, b = max(y0, 0), min(y0 + H * SS, len(canvas))
    if a < b:
        out[a - y0:b - y0] = canvas[a:b]
    return out.reshape(H, SS, *canvas.shape[1:]).mean(1)


# --- MOV_PR: the rules, white on black, 23.5 px a frame; rows 322-2769 of the roll ---
def rules(old):
    f = gfx.font("serif.ttf", 17 * SS)
    lines = []
    for par in (TEXT / "pr.txt").read_text(encoding="utf-8").splitlines():
        if par.startswith("#"):
            continue
        line = ""
        for word in par.split():
            if line and f.getlength(f"{line} {word}") > 420 * SS:
                lines.append(line)
                line = ""
            line = f"{line} {word}".strip()
        if " " not in line and lines:   # no lone last word
            lines[-1], _, word = lines[-1].rpartition(" ")
            line = f"{word} {line}"
        lines.append(line)
    pitch = 2447 / len(lines)
    assert pitch >= 21, f"{len(lines)} lines: too many for the length of the movie"
    page = Image.new("L", (W * SS, 2800 * SS), 0)
    for i, line in enumerate(lines):
        ImageDraw.Draw(page).text((30 * SS, (322 + i * pitch) * SS), line, font=f, fill=255)
    page = np.asarray(page).reshape(2800 * SS, W, SS).mean(2)
    new = [np.repeat(shifted(page, 23.5 * t)[..., None], 3, 2) if t else old[0] for t in range(len(old))]
    return np.array(new).round().astype(np.uint8), range(1, len(old))


# --- ed: the staff roll, 8/3 px a frame, over dimmed pictures; then logos with two copyright lines under them ---
SPEED, ROLL_END, LINES = 8 / 3, 1232, (1302, 1521)   # LINES: up to the first black frame
# middles of the roll's 65 lines (heading and names; a role shares the line of its first name), measured on the unrolled movie
ROWS = """297 345 639 687 735 783 831 879 927 975 1023 1071 1119 1167 1461 1509 1533 1557 1581 1605 1629 1653 1676 1724 1772 1796 1820
1868 1892 1940 1988 2012 2060 2084 2132 2156 2180 2204 2228 2252 2276 2300 2348 2396 2443 2492 2539 2587 2636 2660 2707 2755 2803 2827
2851 2875 2899 2923 2971 3019 3067 3115 3139 3187 3235"""
BLUE, PINK, WHITE = (150, 175, 255), (255, 150, 165), (255, 255, 255)


def put_line(draw, text, y, size, colour, left=None, right=None, centre=None, room=228):
    """One line in the supersampled canvas; (text in brackets) is smaller. Squeezed to `room` px."""
    parts = [(p, size * (0.8 if p.startswith("(") else 1)) for p in re.split(r"(\(.*\))", text) if p]
    wide = sum(gfx.font("ui-bold.ttf", round(s * SS)).getlength(p) for p, s in parts)
    k = min(1, room * SS / wide)
    assert k > 0.72, f"{text!r} is too long for the roll: {k:.2f}"
    f = gfx.font("ui-bold.ttf", round(size * SS))
    cap = f.getbbox("H")
    im = Image.new("L", (int(wide) + 8, round(size * 1.6) * SS), 0)
    x = 0
    for p, s in parts:
        g = gfx.font("ui-bold.ttf", round(s * SS))
        ImageDraw.Draw(im).text((x, im.height / 2 + (cap[3] - cap[1]) / 2 - g.getbbox("H")[3]), p, font=g, fill=255)
        x += g.getlength(p)
    im = im.resize((round(im.width * k), im.height), Image.LANCZOS)
    x = left * SS if left is not None else right * SS - wide * k if right is not None else centre * SS - wide * k / 2
    draw.paste(Image.new("RGB", im.size, colour), (round(x), round(y * SS - im.height / 2)), im)


def roll():
    """The English roll as an opacity-and-colour canvas (premultiplied RGBA 0-1), SS times the height."""
    rows = [line.split("\t") for line in (TEXT / "ed.tsv").read_text(encoding="utf-8").splitlines() if line and line[0] != "#"]
    mids = list(map(int, ROWS.split()))
    assert len(rows) == len(mids), f"{len(rows)} rows for {len(mids)} lines"
    page = Image.new("RGB", (W * SS, 3300 * SS), 0)
    for (jp_role, _, role, name), y in zip(rows, mids):
        if jp_role == "=":
            put_line(page, name, y, 14, PINK, centre=240)
            continue
        if role:
            put_line(page, role, y, 11.5, BLUE, right=232, room=224)
        put_line(page, name, y, 13.5, WHITE, left=244, room=230)
    a = np.asarray(page).reshape(3300 * SS, W, SS, 3).mean(2) / 255
    return np.concatenate([a, a.max(2, keepdims=True)], 2).astype(np.float32)


def uncover(old, mask):
    """old without the masked pixels: each comes from the nearest frames before and after that show it, blended by time."""
    out = old.copy()
    t = np.arange(len(old))[:, None, None]
    for y in range(0, H, 16):
        m, v = mask[:, y:y + 16], old[:, y:y + 16]
        before = np.maximum.accumulate(np.where(m, -1, t), 0)
        after = np.minimum.accumulate(np.where(m, 1 << 20, t)[::-1], 0)[::-1]
        before, after = np.where(before < 0, after, before), np.where(after >= len(old), before, after)
        k = ((t - before) / np.maximum(after - before, 1))[..., None]
        a, b = (np.take_along_axis(v, i[..., None], 0).astype(np.float32) for i in (before, after))
        out[:, y:y + 16] = np.where(m[..., None], a * (1 - k) + b * k, v).round()
    return out


def credits(old):
    new = old.copy()
    part = old[:ROLL_END + 1]
    kernel = np.ones((7, 7), np.uint8)
    mask = np.array([cv2.dilate((f.max(2) > 118).astype(np.uint8), kernel) for f in part]).astype(bool)
    new[:len(part)] = uncover(part, mask)
    page = roll()
    for t in range(len(part)):
        layer = shifted(page, SPEED * t)
        new[t] = (layer[..., :3] * 255 + new[t] * (1 - layer[..., 3:])).round()

    # the copyright lines come up from below, stop at y 228-264 and fade with the logos
    still = old[1420, 228:264]
    ink = cv2.dilate((still.max(2) > 105).astype(np.uint8), np.ones((3, 3), np.uint8))
    page = Image.new("RGB", (W * SS, 36 * SS), 0)
    first, second = "© 2011 Kenji Inoue / PUBLISHED BY ENTERBRAIN, INC. / Baka and Test 2 Production Committee", "© Kenji Inoue / Kadokawa Shoten"
    put_line(page, first, 10, 11, WHITE, centre=240, room=464)
    put_line(page, second, 28, 11, WHITE, centre=240, room=464)
    text = np.asarray(page).reshape(36, SS, W, SS, 3).mean((1, 3)) / 255
    core = still.max(2) > 200   # the old letters go from 233 down to the picture behind them (46): how far the fade is
    for t in range(*LINES):
        y = 228 + max(0, round(SPEED * (1320 - t)))
        n = min(H - y, 36)
        if n <= 0:
            continue
        fade = 1 if t < 1425 else np.clip((old[t, 228:264].max(2)[core].mean() - 46) / 187, 0, 1)
        area = np.zeros((H, W), np.uint8)
        area[y:y + n] = ink[:n]
        clean = cv2.inpaint(old[t][y - 8:].copy(), area[y - 8:], 3, cv2.INPAINT_TELEA)[8:8 + n]
        a = text[:n] * fade
        new[t, y:y + n] = (a * 255 + clean * (1 - a)).round()
    return new, range(8, LINES[1])


def hold(name, new):
    """Where the original repeats a frame in a few bytes, so does the new movie."""
    for i, au in enumerate(pmf.access_units(pmf.es(original(name).read_bytes()))):
        if len(au) < 90 and i:
            new[i] = new[i - 1]


def movie(name):
    """The English movie's bytes, drawn again when its text, fonts or this code changed."""
    files = [ROOT / p for p in ["tools/gfx_movies.py", "tools/pmf.py", "tools/gfx.py", *INPUTS[name]]]
    stamp = hashlib.sha1(b"".join(f.read_bytes().replace(b"\r\n", b"\n") for f in files)).hexdigest()
    out, mark = WORK / f"en/{name}.pmf", WORK / f"en/{name}.sha1"
    if not (out.is_file() and mark.is_file() and mark.read_text() == stamp):
        old = decode(original(name))
        if name == "op":
            import gfx_op
            new, changed = gfx_op.redraw(old)
        else:
            new, changed = {"MOV_PR": rules, "ed": credits}[name](old)
        hold(name, new)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(pmf.replace(original(name).read_bytes(), new, set(changed)))
        mark.write_text(stamp)
        print(f"movie {name}: {len(set(changed))} frames redrawn", flush=True)
    return out.read_bytes()


def edits():
    return {(f"{build.DATA}{n}.pmf", None): movie(n) for n in INPUTS}


def main(argv):
    if argv[:1] == ["sheet"]:
        a, (lo, hi, step) = decode(WORK / f"en/{argv[1]}.pmf"), map(int, argv[3:6])
        cols = int((argv + ["4"])[6]) if len(argv) > 6 else 4
        ims = [a[i] for i in range(lo, min(hi, len(a)), step)]
        page = np.zeros((-(-len(ims) // cols) * H, cols * W, 3), np.uint8)
        for k, im in enumerate(ims):
            page[k // cols * H:(k // cols + 1) * H, k % cols * W:(k % cols + 1) * W] = im
        Image.fromarray(page).save(argv[2])
    else:
        for n in argv or INPUTS:
            movie(n)


if __name__ == "__main__":
    main(sys.argv[1:])
