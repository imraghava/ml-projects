"""Draws the app icons (web/public/icons/*.png) with cairo: a street grid with a diagonal avenue and a route from a
green start pin to a red end pin."""

import math
from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "web" / "public" / "icons"
DEEP, STREET, AVENUE, ROUTE = (0.043, 0.071, 0.125), (0.16, 0.2, 0.28), (0.36, 0.29, 0.16), (1, 1, 1)
GREEN, RED = (0.13, 0.77, 0.37), (0.94, 0.27, 0.27)


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def pin(c, x, y, color):
    c.arc(x, y, 30, 0, 2 * math.pi)
    c.set_source_rgb(*color)
    c.fill()
    c.arc(x, y, 12, 0, 2 * math.pi)
    c.set_source_rgb(*DEEP)
    c.fill()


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
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgb(*STREET)
    c.set_line_width(14)
    for v in range(56, 512, 80):
        c.move_to(v, 30)
        c.line_to(v, 482)
        c.move_to(30, v)
        c.line_to(482, v)
    c.stroke()
    c.set_source_rgb(*AVENUE)
    c.set_line_width(22)
    c.move_to(40, 470)
    c.line_to(470, 60)
    c.stroke()
    # the route: up the grid, along the diagonal, across
    c.set_source_rgb(*ROUTE)
    c.set_line_width(26)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(136, 456)
    c.line_to(136, 376)
    c.line_to(194, 316)
    c.line_to(376, 136)
    c.line_to(376, 56)
    c.stroke()
    pin(c, 136, 456, GREEN)
    pin(c, 376, 56, RED)
    s.write_to_png(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, OUT / "icon-192.png")
    draw(512, OUT / "icon-512.png")
    draw(512, OUT / "icon-maskable-512.png", maskable=True)
    draw(180, OUT / "apple-touch-icon.png")
    print("icons written to", OUT)
