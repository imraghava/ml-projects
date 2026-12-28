"""Project 21 social images: LinkedIn cover 1920x1080, square 1080x1080, portrait poster 1080x1350, story 1080x1920."""

import json
import os
import sys

import cairocffi as cairo
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from videokit import BG, BLUE, GREEN, MUTED, PANEL, RED, SKY, WHITE, rrect, text  # noqa: E402

OUT = os.path.join(HERE, "images")
RES = json.load(open(os.path.join(HERE, "..", "reports", "results.json")))
D = {d["depth"]: d for d in RES["duels"]}
PR = {p["depth"]: p for p in RES["pruning"]}
WT = {w["feature"]: w["weight"] for w in RES["model"]["weights"]}
LINK = "huggingface.co/spaces/imraghava/connect-four"
AMBERY = (0.98, 0.77, 0.27)
BEST = max((d for d in D if d > 1), key=lambda d: D[d]["learned_score"])


def load(path, width):
    tmp = os.path.join(OUT, f"_tmp_{width}_{os.path.basename(path)}.png")
    im = Image.open(path).convert("RGB")
    im.resize((width, round(im.height * width / im.width)), Image.LANCZOS).save(tmp)
    s = cairo.ImageSurface.create_from_png(tmp)
    os.remove(tmp)
    return s


def paste(c, surf, x, y, radius=24, crop_h=None):
    h = crop_h or surf.get_height()
    rrect(c, x - 10, y - 10, surf.get_width() + 20, h + 20, radius + 8, (0.2, 0.24, 0.32))
    c.save()
    rrect(c, x, y, surf.get_width(), h, radius)
    c.clip()
    c.set_source_surface(surf, x, y)
    c.paint()
    c.restore()


def canvas(w, h):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, w, h)
    c = cairo.Context(s)
    g = cairo.LinearGradient(0, 0, w, h)
    g.add_color_stop_rgb(0, 0.10, 0.16, 0.36)
    g.add_color_stop_rgb(1, *BG)
    c.set_source(g)
    c.paint()
    return s, c


def stat(c, x, y, w, big, small, col):
    rrect(c, x, y, w, 150, 22, PANEL, 0.92, stroke=col, lw=3)
    text(c, big, x + w / 2, y + 82, 58, col, 1, "bold", "center")
    text(c, small, x + w / 2, y + 125, 24, WHITE, 1, align="center")


MOB = os.path.join(HERE, "frames_mobile")
STEPS = json.load(open(os.path.join(HERE, "frames", "steps.json")))
DESK = os.path.join(HERE, "frames", "%03d.jpg" % next(s["frame"] for s in STEPS if s["name"] == "move2"))
MSTEPS = {s["name"]: s["file"] for s in json.load(open(os.path.join(MOB, "steps.json")))}


def cover():
    s, c = canvas(1920, 1080)
    text(c, "DAY 14  ·  LUA + FENGARI", 110, 170, 28, SKY, 1, "bold")
    text(c, "A Connect Four AI", 110, 270, 72, WHITE, 1, "bold")
    text(c, "that learned to judge.", 110, 358, 72, AMBERY, 1, "bold")
    for i, ln in enumerate(["Minimax + alpha-beta, plus a model",
                            "trained on 3,000 self-play games."]):
        text(c, ln, 110, 450 + i * 44, 32, MUTED)
    stat(c, 110, 580, 330, f"{D[BEST]['learned_score']:.1f}%", f"of points at depth {BEST}", GREEN)
    stat(c, 470, 580, 330, f"{PR[6]['alphabeta_centre_first']:,}", f"positions vs {PR[6]['minimax']:,}", BLUE)
    text(c, f"100 held-out openings, same search depth · loses at depth 1 ({D[1]['learned_score']:.1f}%)", 110, 785, 24, MUTED)
    text(c, "Lua in your browser · installs on your phone", 110, 880, 30, WHITE, 1, "bold")
    text(c, LINK, 110, 925, 26, SKY)
    text(c, "Raghava Mahankali · AI Engineer", 110, 1000, 26, MUTED)
    paste(c, load(DESK, 960), 900, 150, crop_h=600)
    s.write_to_png(os.path.join(OUT, "linkedin-cover-1920x1080.png"))


def square():
    s, c = canvas(1080, 1080)
    text(c, "Connect Four vs AI", 540, 105, 54, WHITE, 1, "bold", "center")
    text(c, "It learned what a good board is.", 540, 170, 42, AMBERY, 1, "bold", "center")
    ph = load(os.path.join(MOB, MSTEPS["won"]), 420)
    paste(c, ph, 70, 240, crop_h=740)
    stat(c, 540, 300, 470, f"{D[BEST]['learned_score']:.1f}%", f"of points vs hand-written (depth {BEST})", GREEN)
    stat(c, 540, 480, 470, f"{WT['red threats on odd rows']:.3f} vs {WT['red threats on even rows']:.3f}", "odd-row vs even-row threats", BLUE)
    text(c, "minimax + alpha-beta", 775, 740, 34, WHITE, 1, "bold", "center")
    text(c, "+ logistic regression", 775, 785, 30, WHITE, 1, align="center")
    text(c, "Lua, running in your browser", 775, 840, 28, SKY, 1, align="center")
    text(c, "Try it free: link in bio", 775, 930, 30, GREEN, 1, "bold", "center")
    s.write_to_png(os.path.join(OUT, "square-1080x1080.png"))


def poster():
    s, c = canvas(1080, 1350)
    text(c, "DAY 14  ·  LUA + FENGARI", 540, 90, 26, SKY, 1, "bold", "center")
    text(c, "Can you beat", 540, 170, 64, WHITE, 1, "bold", "center")
    text(c, "this Connect Four AI?", 540, 245, 60, AMBERY, 1, "bold", "center")
    ph = load(os.path.join(MOB, MSTEPS["board"]), 440)
    paste(c, ph, 60, 320, crop_h=820)
    for i, (big, small, col) in enumerate([("5", "levels, 1 to 8 moves ahead", GREEN),
                                          (f"{D[BEST]['learned_score']:.1f}%", f"vs hand-written (depth {BEST})", BLUE),
                                          (f"{PR[6]['alphabeta_centre_first']:,}", f"positions, not {PR[6]['minimax']:,}", AMBERY)]):
        stat(c, 560, 340 + i * 185, 460, big, small, col)
    text(c, "100 held-out openings", 790, 920, 26, MUTED, 1, align="center")
    text(c, "minimax + a learned model", 790, 958, 26, MUTED, 1, align="center")
    text(c, "Watch the reel  ·  try it free: link in bio", 540, 1240, 34, WHITE, 1, "bold", "center")
    text(c, "Raghava Mahankali · AI Engineer", 540, 1295, 26, MUTED, 1, align="center")
    s.write_to_png(os.path.join(OUT, "poster-1080x1350.png"))


def story():
    s, c = canvas(1080, 1920)
    text(c, "Four in a row", 540, 200, 72, WHITE, 1, "bold", "center")
    text(c, "vs an AI that thinks ahead", 540, 290, 60, AMBERY, 1, "bold", "center")
    text(c, "Pick how many moves it looks ahead", 540, 370, 34, MUTED, 1, align="center")
    ph = load(os.path.join(MOB, MSTEPS["board"]), 600)
    paste(c, ph, 240, 450, crop_h=1080)
    text(c, "Free, no sign-up, works offline", 540, 1640, 32, WHITE, 1, "bold", "center")
    text(c, "Try it free: tap the link below", 540, 1720, 36, GREEN, 1, "bold", "center")
    s.write_to_png(os.path.join(OUT, "story-1080x1920.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cover()
    square()
    poster()
    story()
    print("images written")
