"""Render reel.mp4 for project 26: a 1-minute vertical (1080x1920) Instagram reel from the phone captures.
Run capture_mobile.py first. Add trending audio in the Instagram app."""

import json
import os
import subprocess
import sys

import cairocffi as cairo
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from videokit import AMBER, BG, BLUE, GREEN, MUTED, PANEL, RED, SKY, WHITE, appear, rrect, text  # noqa: E402, F401

W, H, FPS = 1080, 1920, 30
W_ = W
RES = json.load(open(os.path.join(HERE, "..", "reports", "results.json")))
T = RES["test"]
D, S, L, A = T["Dijkstra"], T["A* straight line"], T["A* learned"], T["A* landmarks (ALT)"]
MOB = os.path.join(HERE, "frames_mobile")
STEPS = json.load(open(os.path.join(MOB, "steps.json")))
PH_W = 760
_cache = {}


def phone(name):
    if name not in _cache:
        out = os.path.join(MOB, "reel_" + name)
        im = Image.open(os.path.join(MOB, name)).convert("RGB")
        im.resize((PH_W, round(im.height * PH_W / im.width)), Image.LANCZOS).save(out)
        _cache[name] = cairo.ImageSurface.create_from_png(out)
    return _cache[name]


def brand(c, a=1.0):
    text(c, "CITY ROUTE PLANNER", W / 2, 120, 30, SKY, a, "bold", "center")


def lines(c, s, y, size, color, a, gap=1.25, weight="bold"):
    for i, ln in enumerate(s.split("\n")):
        text(c, ln, W / 2, y + i * size * gap, size, color, a, weight, "center")


def hook(c, t):
    brand(c, appear(t, 0.1))
    lines(c, "How much of Chicago\ndoes your map app\nhave to search?", 600, 80, WHITE, appear(t, 0.3, 0.6))
    lines(c, "Four algorithms race.", 1080, 66, AMBER, appear(t, 1.6, 0.6))
    lines(c, "35,172 real intersections, C++ in your browser", 1300, 34, MUTED, appear(t, 2.4), weight="normal")


def shot_scene(step):
    def scene(c, t):
        brand(c)
        s = phone(step["file"])
        x, y = (W_ - PH_W) / 2, 190
        a = appear(t, 0.0, 0.35)
        h = min(s.get_height(), 1250)
        rrect(c, x - 14, y - 14, PH_W + 28, h + 28, 46, (0.2, 0.24, 0.32), a)
        c.save()
        rrect(c, x, y, PH_W, h, 34)
        c.clip()
        c.set_source_surface(s, x, y)
        c.paint_with_alpha(a)
        c.restore()
        cy = y + h + 150
        ac = appear(t, 0.3, 0.5)
        rrect(c, 60, cy - 90, W_ - 120, 220, 28, PANEL, ac)
        lines(c, step["caption"], cy - 10, 46, WHITE, ac)
    return scene


def work(c, t):
    brand(c)
    lines(c, "Nodes explored\nper trip", 360, 64, WHITE, appear(t, 0.1))
    lines(c, f"Mean of {D['trips']:,} new trips across Chicago", 580, 32, MUTED, appear(t, 0.5), weight="normal")
    rows = [("Dijkstra", D, RED), ("A* straight line", S, AMBER), ("A* learned", L, GREEN), ("A* landmarks", A, SKY)]
    for i, (name, s, col) in enumerate(rows):
        a = appear(t, 0.8 + i * 0.3)
        g = appear(t, 1.0 + i * 0.3, 1.0)
        y = 700 + i * 150
        text(c, name, 70, y + 54, 36, WHITE, a, "bold")
        bw = max(14, (W_ - 420 - 210) * s["mean_expanded"] / D["mean_expanded"] * g)
        rrect(c, 400, y, bw, 76, 14, col, a)
        text(c, f"{s['mean_expanded'] * g:,.0f}", 400 + bw + 20, y + 54, 40, WHITE, a * g, "bold")
    lines(c, f"Learned guess: {L['mean_expanded'] / D['mean_expanded'] * 100:.1f}% of Dijkstra's work", 1400, 40, GREEN, appear(t, 2.6))
    lines(c, f"...but {100 - L['optimal_pct']:.1f}% of its routes are a bit slower", 1490, 40, RED, appear(t, 3.2))
    lines(c, "Landmarks: less work, always exact", 1580, 40, SKY, appear(t, 3.8))


def results(c, t):
    brand(c)
    lines(c, "What's inside", 400, 64, WHITE, appear(t, 0.1))
    cards = [("40,000", "exact travel times\nto learn the guess from", GREEN),
             (f"{RES['graph']['intersections']:,}", "Chicago intersections,\nCity of Chicago data", BLUE),
             ("0", "servers: C++ runs in\nyour browser (WebAssembly)", AMBER)]
    for i, (big, small, col) in enumerate(cards):
        a = appear(t, 0.6 + i * 0.4)
        y = 560 + i * 360
        rrect(c, 120, y, W_ - 240, 300, 30, PANEL, a, stroke=col, lw=4)
        text(c, big, W_ / 2, y + 140, 96, col, a, "bold", "center")
        for j, ln in enumerate(small.split("\n")):
            text(c, ln, W_ / 2, y + 205 + j * 44, 36, WHITE, a, align="center")


def outro(c, t):
    brand(c, appear(t, 0.1))
    lines(c, "Free. No sign-up.\nWorks offline.", 640, 86, WHITE, appear(t, 0.3))
    lines(c, "Link in bio", 1000, 60, GREEN, appear(t, 1.0))
    lines(c, "Install it on your phone from the link", 1150, 34, MUTED, appear(t, 1.5), weight="normal")
    lines(c, "Raghava Mahankali \u00b7 AI Engineer", 1500, 40, WHITE, appear(t, 2.0))


SCENES = ([(hook, 4.5)] + [(shot_scene(s), s["sec"] + 1.2) for s in STEPS[:4]] + [(work, 9.0)]
          + [(shot_scene(s), s["sec"] + 1.2) for s in STEPS[4:]] + [(results, 7.0), (outro, 5.0)])


def render(out):
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    for fn, dur in SCENES:
        for i in range(int(round(dur * FPS))):
            t = i / FPS
            c = cairo.Context(surf)
            c.set_source_rgb(*BG)
            c.paint()
            fn(c, t)
            f = min(1.0, t / 0.25, (dur - t) / 0.25)
            if f < 1:
                c.set_source_rgba(*BG, 1 - max(f, 0))
                c.paint()
            surf.flush()
            p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    p.wait()


if __name__ == "__main__":
    if sys.argv[1:] == ["stills"]:
        for k, (fn, dur) in enumerate(SCENES):
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
            c = cairo.Context(s)
            c.set_source_rgb(*BG)
            c.paint()
            fn(c, dur - 0.5)
            s.write_to_png(os.path.join(HERE, f"still_reel_{k:02d}.png"))
    else:
        render(os.path.join(HERE, "reel.mp4"))
        print("total", sum(d for _, d in SCENES), "s")
