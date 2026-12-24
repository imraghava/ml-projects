"""Project 17 social images: LinkedIn cover 1920x1080, square 1080x1080, portrait poster 1080x1350, story 1080x1920."""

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
ALL, NEW = RES["test_all_gifts"], RES["test_new_gifts"]
P5 = ALL["hybrid"]["precision_at_5"] * 100
P5R = ALL["tag_rules"]["precision_at_5"] * 100
TOP = ALL["hybrid"]["top_pick_is_favourite"] * 100
NEWP = NEW["model"]["precision_at_5"] * 100
LINK = "huggingface.co/spaces/imraghava/gift-finder"
AMBERY = (0.98, 0.75, 0.25)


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


DESK = os.path.join(HERE, "frames", "005.jpg")


def cover():
    s, c = canvas(1920, 1080)
    text(c, "DAY 10  ·  DART + FLUTTER WEB", 110, 170, 28, SKY, 1, "bold")
    text(c, "Five questions.", 110, 270, 80, WHITE, 1, "bold")
    text(c, "Six gift ideas.", 110, 365, 80, GREEN, 1, "bold")
    for i, ln in enumerate(["A gift finder that ranks 150 gifts for the person",
                            "and tells you why, right in your browser."]):
        text(c, ln, 110, 450 + i * 44, 32, MUTED)
    stat(c, 110, 580, 330, f"{P5:.1f}%", f"precision@5 (rules {P5R:.1f}%)", GREEN)
    stat(c, 470, 580, 330, f"{TOP:.1f}%", "top pick is a favourite", AMBERY)
    text(c, "Held-out test on 2,000 simulated people · logistic regression from scratch", 110, 785, 24, MUTED)
    text(c, "Dart in your browser · installs on your phone", 110, 880, 30, WHITE, 1, "bold")
    text(c, LINK, 110, 925, 26, SKY)
    text(c, "Raghava Mahankali · AI Engineer", 110, 1000, 26, MUTED)
    paste(c, load(DESK, 960), 900, 150, crop_h=600)
    s.write_to_png(os.path.join(OUT, "linkedin-cover-1920x1080.png"))


def square():
    s, c = canvas(1080, 1080)
    text(c, "Stuck on a gift?", 540, 105, 52, WHITE, 1, "bold", "center")
    text(c, "Five questions, six ideas.", 540, 170, 48, GREEN, 1, "bold", "center")
    ph = load(os.path.join(MOB, "02.png"), 420)
    paste(c, ph, 70, 240, crop_h=740)
    stat(c, 540, 300, 470, f"{P5:.1f}%", f"precision@5 vs {P5R:.1f}% for rules", GREEN)
    stat(c, 540, 480, 470, f"{TOP:.1f}%", "top pick is a favourite", AMBERY)
    text(c, "Gift Finder", 775, 740, 38, WHITE, 1, "bold", "center")
    text(c, "a recommender with reasons", 775, 785, 30, WHITE, 1, align="center")
    text(c, "Dart + Flutter Web", 775, 840, 28, SKY, 1, align="center")
    text(c, "Try it free: link in bio", 775, 930, 30, GREEN, 1, "bold", "center")
    s.write_to_png(os.path.join(OUT, "square-1080x1080.png"))


def poster():
    s, c = canvas(1080, 1350)
    text(c, "DAY 10  ·  DART + FLUTTER WEB", 540, 90, 26, SKY, 1, "bold", "center")
    text(c, "The right gift,", 540, 170, 64, WHITE, 1, "bold", "center")
    text(c, "and why", 540, 245, 64, GREEN, 1, "bold", "center")
    ph = load(os.path.join(MOB, "03.png"), 440)
    paste(c, ph, 60, 320, crop_h=820)
    for i, (big, small, col) in enumerate([(f"{P5:.1f}%", "precision@5, held-out test", GREEN),
                                          (f"{P5R:.1f}%", "hand-written rules", AMBERY),
                                          (f"{NEWP:.1f}%", "on gifts it never saw", BLUE)]):
        stat(c, 560, 340 + i * 185, 460, big, small, col)
    text(c, "2,000 simulated people", 790, 920, 26, MUTED, 1, align="center")
    text(c, "345 answer-by-gift features", 790, 958, 26, MUTED, 1, align="center")
    text(c, "Watch the reel  ·  try it free: link in bio", 540, 1240, 34, WHITE, 1, "bold", "center")
    text(c, "Raghava Mahankali · AI Engineer", 540, 1295, 26, MUTED, 1, align="center")
    s.write_to_png(os.path.join(OUT, "poster-1080x1350.png"))


def story():
    s, c = canvas(1080, 1920)
    text(c, "Need a last-minute", 540, 200, 72, WHITE, 1, "bold", "center")
    text(c, "gift idea?", 540, 290, 72, GREEN, 1, "bold", "center")
    text(c, "Five questions, six picks, and the reasons", 540, 370, 34, MUTED, 1, align="center")
    ph = load(os.path.join(MOB, "02.png"), 600)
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
