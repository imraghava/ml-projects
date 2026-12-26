"""Draws the app icons (web/icons/*.png) with cairo: an open storybook with a spiral of words, on deep navy."""

import math
from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "web" / "icons"
NAVY, DEEP, PAPER, EDGE, AMBER, INK = (0.12, 0.18, 0.34), (0.043, 0.071, 0.125), (0.98, 0.96, 0.90), (0.85, 0.78, 0.62), (0.95, 0.71, 0.27), (0.35, 0.30, 0.22)


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def page(c, side):
    # one page of the open book: a curved top and bottom edge, the spine at x=256
    x0, x1 = 256, 256 + side * 196
    c.move_to(x0, 182)
    c.curve_to(x0 + side * 60, 150, x1 - side * 70, 150, x1, 166)
    c.line_to(x1, 380)
    c.curve_to(x1 - side * 70, 364, x0 + side * 60, 364, x0, 396)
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
    k = 0.72 if maskable else 0.92
    c.translate(256 * (1 - k), 256 * (1 - k) + 20)
    c.scale(k, k)
    for side in (-1, 1):
        page(c, side)
        c.set_source_rgb(*PAPER)
        c.fill_preserve()
        c.set_source_rgb(*EDGE)
        c.set_line_width(6)
        c.stroke()
    # lines of text on the left page
    c.set_source_rgb(*INK)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(12)
    for i, w in enumerate([130, 150, 110, 140]):
        y = 222 + i * 40
        c.move_to(232 - w, y)
        c.line_to(232, y - 4)
        c.stroke()
    # a spiral of words being spun on the right page
    c.set_source_rgb(*AMBER)
    c.set_line_width(14)
    cx, cy = 356, 266
    first = True
    for i in range(0, 300):
        t = i / 299 * 2.7 * math.pi
        r = 6 + 9.5 * t
        x, y = cx + r * math.cos(t), cy + r * math.sin(t) * 0.9
        if first:
            c.move_to(x, y)
            first = False
        else:
            c.line_to(x, y)
    c.stroke()
    c.arc(cx, cy, 11, 0, 2 * math.pi)
    c.fill()
    s.write_to_png(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, OUT / "icon-192.png")
    draw(512, OUT / "icon-512.png")
    draw(512, OUT / "icon-maskable-512.png", maskable=True)
    draw(180, OUT / "apple-touch-icon.png")
    print("icons written")
