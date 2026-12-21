"""Render reel.mp4: a 1-minute vertical (1080x1920) Instagram reel from the phone captures.
Run capture_mobile.py first. Add trending audio in the Instagram app."""

import json
import os
import subprocess
import sys

import cairocffi as cairo
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from videokit import AMBER, BG, BLUE, GREEN, MUTED, PANEL, RED, SKY, WHITE, appear, rrect, text  # noqa: E402

W, H, FPS = 1080, 1920, 30
R = json.load(open(os.path.join(HERE, "..", "reports", "results.json")))
S = {r["strategy"]: r for r in R["strategies"]}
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
    text(c, "SALARY NEGOTIATION SIMULATOR", W / 2, 120, 30, SKY, a, "bold", "center")


def lines(c, s, y, size, color, a, gap=1.25, weight="bold"):
    for i, ln in enumerate(s.split("\n")):
        text(c, ln, W / 2, y + i * size * gap, size, color, a, weight, "center")


def hook(c, t):
    brand(c, appear(t, 0.1))
    a1 = appear(t, 0.3, 0.6)
    lines(c, "Your boss has a\nhidden number.", 720, 88, WHITE, a1)
    a2 = appear(t, 1.6, 0.6)
    lines(c, "Can AI find it?", 1050, 88, GREEN, a2)
    lines(c, "Practise asking for a raise against an AI boss", 1300, 34, MUTED, appear(t, 2.4), weight="normal")


def shot_scene(step):
    def scene(c, t):
        brand(c)
        s = phone(step["file"])
        x, y = (W - PH_W) / 2, 190
        a = appear(t, 0.0, 0.35)
        rrect(c, x - 14, y - 14, PH_W + 28, s.get_height() + 28, 46, (0.2, 0.24, 0.32), a)
        c.save()
        rrect(c, x, y, PH_W, s.get_height(), 34)
        c.clip()
        c.set_source_surface(s, x, y)
        c.paint_with_alpha(a)
        c.restore()
        cy = y + s.get_height() + 110
        ac = appear(t, 0.3, 0.5)
        rrect(c, 60, cy - 70, W - 120, 220, 28, PANEL, ac)
        lines(c, step["caption"], cy + 10, 46, WHITE, ac)
    return scene


def bayes(c, t):
    brand(c)
    lines(c, "How the coach thinks", 420, 64, WHITE, appear(t, 0.1))
    text(c, "belief  ∝  prior × evidence", W / 2, 560, 50, AMBER, appear(t, 0.6), "bold", "center", font="DejaVu Sans Mono")
    clues = [("The first offer", "narrows the limit to a band", BLUE),
             ("Each counter-offer", "reveals how far they'll go", BLUE),
             ("Their words", "\"above our budget\" = limit is lower", RED),
             ("2,415 possible bosses", "updated after every move", GREEN)]
    for i, (h, sub, col) in enumerate(clues):
        a = appear(t, 1.2 + i * 0.6)
        y = 720 + i * 230
        rrect(c, 90, y, W - 180, 190, 26, PANEL, a, stroke=col, lw=3)
        text(c, h, W / 2, y + 85, 46, col, a, "bold", "center")
        text(c, sub, W / 2, y + 145, 34, WHITE, a, align="center")


def results(c, t):
    brand(c)
    lines(c, "1,000 AI bosses.\nWho got the most?", 360, 64, WHITE, appear(t, 0.1))
    rows = [("Bayesian coach", "coach", GREEN), ("Ask for 10% more", "ten_percent", BLUE),
            ("Accept first offer", "accept_first", AMBER), ("Split the difference", "split", AMBER),
            ("Anchor 25% high", "anchor_high", RED)]
    for i, (lab, k, col) in enumerate(rows):
        a = appear(t, 0.8 + i * 0.3)
        g = appear(t, 1.0 + i * 0.3, 1.2)
        v = S[k]["share_of_limit"]
        y = 660 + i * 190
        text(c, lab, 90, y, 40, WHITE if k == "coach" else MUTED, a, "bold")
        bw = (W - 180 - 200) * v * g
        rrect(c, 90, y + 30, max(bw, 10), 70, 14, col, a)
        text(c, f"{100 * v * g:.1f}%", 90 + bw + 20, y + 82, 42, WHITE, a * g, "bold")
    lines(c, "% of the boss's hidden limit you get", 1680, 32, MUTED, appear(t, 2.5), weight="normal")


def outro(c, t):
    brand(c, appear(t, 0.1))
    lines(c, "Try it free.\nNo sign-up.", 640, 90, WHITE, appear(t, 0.3))
    lines(c, "Link in bio", 1000, 60, GREEN, appear(t, 1.0))
    lines(c, "Works on your phone · Python in your browser", 1150, 34, MUTED, appear(t, 1.5), weight="normal")
    lines(c, "Raghava Mahankali · AI Engineer", 1500, 40, WHITE, appear(t, 2.0))


SCENES = [(hook, 4.0)] + [(shot_scene(s), s["sec"] + 1.2) for s in STEPS[:6]] + [(bayes, 7.0), (shot_scene(STEPS[6]), 5.5), (results, 7.5), (outro, 5.0)]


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
