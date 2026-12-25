"""Render reel.mp4 for project 18: a 1-minute vertical (1080x1920) Instagram reel from the phone captures.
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
RES = json.load(open(os.path.join(HERE, "..", "reports", "results.json")))
F, S, T, B = RES["fairness"], RES["sample_group"], RES["test"], RES["bigger_groups"]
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
    text(c, "SECRET SANTA MATCHER", W / 2, 120, 30, SKY, a, "bold", "center")


def lines(c, s, y, size, color, a, gap=1.25, weight="bold"):
    for i, ln in enumerate(s.split("\n")):
        text(c, ln, W / 2, y + i * size * gap, size, color, a, weight, "center")


def hook(c, t):
    brand(c, appear(t, 0.1))
    lines(c, "Drawing names\nfrom a hat?", 700, 80, WHITE, appear(t, 0.3, 0.6))
    lines(c, "It isn't fair.", 1020, 80, RED, appear(t, 1.6, 0.6))
    lines(c, "So I built a fair one, in R, in your browser", 1300, 34, MUTED, appear(t, 2.4), weight="normal")


def shot_scene(step):
    def scene(c, t):
        brand(c)
        s = phone(step["file"])
        x, y = (W - PH_W) / 2, 190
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
        rrect(c, 60, cy - 90, W - 120, 220, 28, PANEL, ac)
        lines(c, step["caption"], cy - 10, 46, WHITE, ac)
    return scene


def learn(c, t):
    brand(c)
    lines(c, "The paper hat\nvs a fair draw", 380, 64, WHITE, appear(t, 0.1))
    lines(c, f"{F['groups']} test groups, {F['draws_per_group']:,} draws each:\nthe biggest gap from the fair chance", 600, 34, MUTED, appear(t, 0.5), weight="normal")
    rows = [("paper hat", F["hat_mean_max_gap"] * 100, RED),
            ("this app", F["exact_mean_max_gap"] * 100, GREEN)]
    vmax = F["hat_mean_max_gap"] * 100
    for i, (name, v, col) in enumerate(rows):
        a = appear(t, 0.9 + i * 0.3)
        g = appear(t, 1.1 + i * 0.3, 1.2)
        y = 820 + i * 240
        text(c, name, 90, y, 44, WHITE, a, "bold")
        bw = max(14, (W - 180 - 300) * v / vmax * g)
        rrect(c, 90, y + 26, bw, 80, 14, col, a)
        text(c, f"{v * g:.1f} points", 90 + bw + 20, y + 84, 42, WHITE, a * g, "bold")
    lines(c, "The app's gap is just noise from 2,000 draws", 1420, 32, MUTED, appear(t, 2.4), weight="normal")
    lines(c, f"Hat: {S['worst']['giver']} gets {S['worst']['recipient']} {S['worst']['hat'] * 100:.0f}% of the time\n(fair: {S['worst']['fair'] * 100:.0f}%)", 1560, 38, AMBER, appear(t, 2.8))


def results(c, t):
    brand(c)
    lines(c, "What's inside", 400, 64, WHITE, appear(t, 0.1))
    cards = [(f"{S['valid_draws']:,}", "valid draws for 8 people,\ncounted exactly in R", GREEN),
             (f"{B['model']['mae_bits']:.2f} bits", "error of the trained estimate\non groups bigger than training", BLUE),
             ("0", "servers: R runs in\nyour browser (webR)", AMBER)]
    for i, (big, small, col) in enumerate(cards):
        a = appear(t, 0.6 + i * 0.4)
        y = 560 + i * 360
        rrect(c, 120, y, W - 240, 300, 30, PANEL, a, stroke=col, lw=4)
        text(c, big, W / 2, y + 140, 96, col, a, "bold", "center")
        for j, ln in enumerate(small.split("\n")):
            text(c, ln, W / 2, y + 205 + j * 44, 36, WHITE, a, align="center")


def outro(c, t):
    brand(c, appear(t, 0.1))
    lines(c, "Free. No sign-up.\nWorks offline.", 640, 86, WHITE, appear(t, 0.3))
    lines(c, "Link in bio", 1000, 60, GREEN, appear(t, 1.0))
    lines(c, "Install it on your phone from the link", 1150, 34, MUTED, appear(t, 1.5), weight="normal")
    lines(c, "Raghava Mahankali \u00b7 AI Engineer", 1500, 40, WHITE, appear(t, 2.0))


SCENES = ([(hook, 4.0)] + [(shot_scene(s), s["sec"] + 2.0) for s in STEPS[:4]] + [(learn, 9.0)]
          + [(shot_scene(s), s["sec"] + 2.0) for s in STEPS[4:]] + [(results, 8.0), (outro, 5.0)])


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
