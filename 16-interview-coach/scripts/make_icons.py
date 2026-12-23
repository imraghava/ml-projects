"""Draws the app icons (src/Coach.Web/wwwroot/icons/*.png): a speech bubble made of four STAR-coloured bars and a star."""

import math
from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "src" / "Coach.Web" / "wwwroot" / "icons"
NAVY, DEEP = (0.08, 0.13, 0.24), (0.04, 0.07, 0.15)
COLS = [(0.36, 0.61, 0.96), (0.69, 0.49, 0.95), (0.20, 0.79, 0.54), (0.96, 0.72, 0.24)]


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()


def star(c, cx, cy, r):
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        (c.move_to if i == 0 else c.line_to)(cx + rr * math.cos(a), cy + rr * math.sin(a))
    c.close_path()


def draw(size, path, maskable=False):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(s)
    c.scale(size / 512, size / 512)
    g = cairo.LinearGradient(0, 0, 512, 512)
    g.add_color_stop_rgb(0, *NAVY)
    g.add_color_stop_rgb(1, *DEEP)
    if maskable:
        c.rectangle(0, 0, 512, 512)
    else:
        rrect(c, 0, 0, 512, 512, 112)
    c.set_source(g)
    c.fill()
    k = 0.74 if maskable else 1.0
    c.translate(256 * (1 - k), 256 * (1 - k))
    c.scale(k, k)
    # speech bubble
    rrect(c, 70, 96, 372, 270, 56)
    c.move_to(150, 350)
    c.line_to(120, 438)
    c.line_to(232, 360)
    c.close_path()
    c.set_source_rgb(0.93, 0.95, 1.0)
    c.fill()
    # four bars: Situation, Task, Action (longest), Result
    widths = [150, 110, 250, 190]
    for i, (w, col) in enumerate(zip(widths, COLS)):
        rrect(c, 112, 130 + i * 52, w, 34, 12)
        c.set_source_rgb(*col)
        c.fill()
    c.set_source_rgb(*COLS[3])
    star(c, 392, 302, 50)
    c.fill()
    s.write_to_png(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, OUT / "icon-192.png")
    draw(512, OUT / "icon-512.png")
    draw(512, OUT / "icon-maskable-512.png", maskable=True)
    draw(180, OUT / "apple-touch-icon.png")
    print("icons written")
