"""Project 16 social images: LinkedIn cover 1920x1080, square 1080x1080, portrait poster 1080x1350, story 1080x1920."""

import json
import os
import sys

import cairocffi as cairo
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
from videokit import BG, BLUE, GREEN, MUTED, PANEL, RED, SKY, WHITE, rrect, text  # noqa: E402,F401

OUT = os.path.join(HERE, "images")
RES = json.load(open(os.path.join(HERE, "..", "reports", "results.json")))
FINAL, KEYS = RES["test"][-1], RES["test"][2]
ACC = FINAL["accuracy"] * 100
KACC = KEYS["accuracy"] * 100
D = RES["data"]
LINK = "huggingface.co/spaces/imraghava/interview-coach"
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


DESK = os.path.join(HERE, "frames", "000.jpg")
MOB = os.path.join(HERE, "frames_mobile")


def cover():
    s, c = canvas(1920, 1080)
    text(c, "PROJECT 16  ·  C# + BLAZOR WEBASSEMBLY", 110, 170, 28, SKY, 1, "bold")
    text(c, "\"Tell me about", 110, 270, 80, WHITE, 1, "bold")
    text(c, "a time when...\"", 110, 365, 80, GREEN, 1, "bold")
    for i, ln in enumerate(["An interview coach that labels every sentence:",
                            "Situation, Task, Action or Result, and scores it."]):
        text(c, ln, 110, 450 + i * 44, 32, MUTED)
    stat(c, 110, 580, 330, f"{ACC:.1f}%", "sentences right", GREEN)
    stat(c, 470, 580, 330, f"{KACC:.1f}%", "keyword rules", AMBERY)
    text(c, f"Held-out test: {D['test_answers']} hand-written answers · trained on synthetic ones", 110, 785, 24, MUTED)
    text(c, "C# in your browser · installs on your phone", 110, 880, 30, WHITE, 1, "bold")
    text(c, LINK, 110, 925, 26, SKY)
    text(c, "Raghava Mahankali · AI Engineer", 110, 1000, 26, MUTED)
    paste(c, load(DESK, 960), 900, 150, crop_h=600)
    s.write_to_png(os.path.join(OUT, "linkedin-cover-1920x1080.png"))


def square():
    s, c = canvas(1080, 1080)
    text(c, "Is your interview answer good?", 540, 105, 50, WHITE, 1, "bold", "center")
    text(c, "I built a coach that scores it.", 540, 170, 48, GREEN, 1, "bold", "center")
    ph = load(os.path.join(MOB, "01.png"), 420)
    paste(c, ph, 70, 240, crop_h=740)
    stat(c, 540, 300, 470, f"{ACC:.1f}%", "sentences labelled right", GREEN)
    stat(c, 540, 480, 470, "S · T · A · R", "every part checked", AMBERY)
    text(c, "Interview Answer Coach", 775, 740, 38, WHITE, 1, "bold", "center")
    text(c, "a STAR score and tips", 775, 785, 30, WHITE, 1, align="center")
    text(c, "C# + Blazor WebAssembly", 775, 840, 28, SKY, 1, align="center")
    text(c, "Try it free: link in bio", 775, 930, 30, GREEN, 1, "bold", "center")
    s.write_to_png(os.path.join(OUT, "square-1080x1080.png"))


def poster():
    s, c = canvas(1080, 1350)
    text(c, "PROJECT 16  ·  C# + BLAZOR WEBASSEMBLY", 540, 90, 26, SKY, 1, "bold", "center")
    text(c, "Nail your", 540, 170, 64, WHITE, 1, "bold", "center")
    text(c, "STAR answers", 540, 245, 64, GREEN, 1, "bold", "center")
    ph = load(os.path.join(MOB, "02.png"), 440)
    paste(c, ph, 60, 320, crop_h=820)
    for i, (big, small, col) in enumerate([(f"{ACC:.1f}%", "sentences labelled right", GREEN),
                                          (f"{KACC:.1f}%", "for keyword rules", AMBERY),
                                          (f"{FINAL['missing_parts_caught']} of {FINAL['missing_parts_total']}", "missing parts caught", BLUE)]):
        stat(c, 560, 340 + i * 185, 460, big, small, col)
    text(c, f"on {D['test_answers']} hand-written answers it never saw", 790, 920, 26, MUTED, 1, align="center")
    text(c, "trained only on synthetic answers", 790, 958, 26, MUTED, 1, align="center")
    text(c, "Watch the reel  ·  try it free: link in bio", 540, 1240, 34, WHITE, 1, "bold", "center")
    text(c, "Raghava Mahankali · AI Engineer", 540, 1295, 26, MUTED, 1, align="center")
    s.write_to_png(os.path.join(OUT, "poster-1080x1350.png"))


def story():
    s, c = canvas(1080, 1920)
    text(c, "Job interview", 540, 200, 72, WHITE, 1, "bold", "center")
    text(c, "coming up?", 540, 290, 72, GREEN, 1, "bold", "center")
    text(c, "Score your answers with the STAR method", 540, 370, 34, MUTED, 1, align="center")
    ph = load(os.path.join(MOB, "01.png"), 600)
    paste(c, ph, 240, 450, crop_h=1080)
    text(c, "Paste an answer, get a score and tips", 540, 1640, 32, WHITE, 1, "bold", "center")
    text(c, "Try it free: tap the link below", 540, 1720, 36, GREEN, 1, "bold", "center")
    s.write_to_png(os.path.join(OUT, "story-1080x1920.png"))


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    cover()
    square()
    poster()
    story()
    print("images written")
