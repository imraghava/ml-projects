"""Draws the app icons (web/icons/*.png) with Pillow: a three-petal flower, one petal per species colour."""

import math
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "web" / "icons"
BG, COLS = (20, 16, 42), [(244, 114, 182), (96, 165, 250), (167, 139, 250)]


def draw(size, name, maskable=False):
    s = 4 * size
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if maskable:
        d.rectangle([0, 0, s, s], fill=BG)
    else:
        d.rounded_rectangle([0, 0, s - 1, s - 1], radius=s * 0.22, fill=BG)
    k = 0.32 if maskable else 0.38
    c = s / 2
    for i, col in enumerate(COLS):
        a = -math.pi / 2 + i * 2 * math.pi / 3
        px, py = c + math.cos(a) * s * k * 0.55, c + math.sin(a) * s * k * 0.55
        r = s * k * 0.45
        d.ellipse([px - r, py - r, px + r, py + r], fill=col)
    r = s * k * 0.2
    d.ellipse([c - r, c - r, c + r, c + r], fill=(253, 230, 138))
    im.resize((size, size), Image.LANCZOS).save(OUT / name)


OUT.mkdir(parents=True, exist_ok=True)
draw(192, "icon-192.png")
draw(512, "icon-512.png")
draw(512, "icon-maskable-512.png", maskable=True)
