"""Draws the app icons (web/icons/*.png) with cairo: three name tags joined in a loop of arrows, on deep navy."""

import math
from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "web" / "icons"
NAVY, DEEP, RED, GOLD, GREEN, WHITE = (0.11, 0.17, 0.33), (0.043, 0.075, 0.14), (0.95, 0.37, 0.36), (0.96, 0.72, 0.24), (0.25, 0.70, 0.50), (0.96, 0.97, 0.99)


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
    g = cairo.LinearGradient(0, 0, 512, 512)
    g.add_color_stop_rgb(0, *NAVY)
    g.add_color_stop_rgb(1, *DEEP)
    if maskable:
        c.rectangle(0, 0, 512, 512)
    else:
        rrect(c, 0, 0, 512, 512, 112)
    c.set_source(g)
    c.fill()
    k = 0.72 if maskable else 1.0
    c.translate(256 * (1 - k), 256 * (1 - k))
    c.scale(k, k)
    cx, cy, R = 256, 270, 128
    cols = [RED, GOLD, GREEN]
    angles = [-90, 30, 150]
    # arrows around the loop
    c.set_line_width(22)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, a in enumerate(angles):
        a0, a1 = math.radians(a + 32), math.radians(a + 120 - 32)
        c.set_source_rgb(*cols[i])
        c.arc(cx, cy, R, a0, a1)
        c.stroke()
        # arrow head at a1
        hx, hy = cx + R * math.cos(a1), cy + R * math.sin(a1)
        tx, ty = -math.sin(a1), math.cos(a1)
        nx, ny = math.cos(a1), math.sin(a1)
        c.move_to(hx + tx * 34, hy + ty * 34)
        c.line_to(hx + nx * 30 - tx * 6, hy + ny * 30 - ty * 6)
        c.line_to(hx - nx * 30 - tx * 6, hy - ny * 30 - ty * 6)
        c.close_path()
        c.fill()
    # three people (gift tags)
    for i, a in enumerate(angles):
        x, y = cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))
        c.set_source_rgb(*WHITE)
        c.arc(x, y, 50, 0, 2 * math.pi)
        c.fill()
        c.set_source_rgb(*cols[i])
        c.arc(x, y - 12, 16, 0, 2 * math.pi)
        c.fill()
        c.arc(x, y + 34, 28, math.pi, 2 * math.pi)
        c.fill()
    s.write_to_png(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, OUT / "icon-192.png")
    draw(512, OUT / "icon-512.png")
    draw(512, OUT / "icon-maskable-512.png", maskable=True)
    draw(180, OUT / "apple-touch-icon.png")
    print("icons written")
