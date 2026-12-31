"""Draws the app icons (web/icons/*.png) with cairo: four bars of a year chart, with three coloured clusters of
dots above them."""

import math
from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "web" / "icons"
DEEP = (0.043, 0.071, 0.125)
BLUE, AMBER, GREEN, SKY = (0.231, 0.510, 0.965), (0.961, 0.620, 0.043), (0.133, 0.773, 0.369), (0.58, 0.77, 0.99)


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def draw(size, path, maskable=False):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(s)
    c.scale(size / 512, size / 512)
    if maskable:
        c.rectangle(0, 0, 512, 512)
    else:
        rrect(c, 0, 0, 512, 512, 112)
    c.set_source_rgb(*DEEP)
    c.fill()
    k = 0.72 if maskable else 0.86
    c.translate(256 * (1 - k), 256 * (1 - k))
    c.scale(k, k)
    for i, h in enumerate([120, 190, 150, 250]):
        rrect(c, 70 + i * 100, 460 - h, 72, h, 14)
        c.set_source_rgb(*SKY)
        c.fill()
    for (cx, cy, col) in [(130, 150, BLUE), (260, 90, AMBER), (390, 160, GREEN)]:
        for dx, dy in [(-26, -8), (20, -22), (6, 22), (-12, 30), (32, 14)]:
            c.arc(cx + dx, cy + dy, 15, 0, 2 * math.pi)
            c.set_source_rgb(*col)
            c.fill()
    s.write_to_png(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, OUT / "icon-192.png")
    draw(512, OUT / "icon-512.png")
    draw(512, OUT / "icon-maskable-512.png", maskable=True)
    draw(180, OUT / "apple-touch-icon.png")
    print("icons written to", OUT)
