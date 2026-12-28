"""Draws the app icons (web/public/icons/*.png) with cairo: a blue Connect Four grid with a diagonal four of red discs."""

import math
from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "web" / "public" / "icons"
BLUE, DEEP, NAVY = (0.17, 0.37, 0.84), (0.043, 0.071, 0.125), (0.11, 0.25, 0.60)
RED, YELLOW = (0.94, 0.31, 0.31), (0.96, 0.77, 0.27)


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
    k = 0.72 if maskable else 0.9
    c.translate(256 * (1 - k), 256 * (1 - k))
    c.scale(k, k)
    rrect(c, 46, 70, 420, 372, 44)
    c.set_source_rgb(*BLUE)
    c.fill()
    # 4 x 4 holes; a red diagonal four, some yellow discs
    pattern = ["...R", "..RY", ".RYY", "RYRY"]
    for row in range(4):
        for col in range(4):
            cx, cy = 110 + col * 97, 130 + row * 84
            ch = pattern[row][col]
            c.arc(cx, cy, 36, 0, 2 * math.pi)
            c.set_source_rgb(*(RED if ch == "R" else YELLOW if ch == "Y" else DEEP))
            c.fill()
    s.write_to_png(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, OUT / "icon-192.png")
    draw(512, OUT / "icon-512.png")
    draw(512, OUT / "icon-maskable-512.png", maskable=True)
    draw(180, OUT / "apple-touch-icon.png")
    print("icons written to", OUT)
