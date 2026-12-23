"""Draws the app icons (web/icons/*.png) with cairo: a week of check-ins whose streak climbs to a star."""

from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "web" / "icons"
NAVY, DEEP, GOLD, GREEN, DIM = (0.08, 0.13, 0.24), (0.04, 0.07, 0.15), (0.965, 0.77, 0.33), (0.25, 0.82, 0.55), (0.18, 0.26, 0.44)


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -1.5708, 0)
    c.arc(x + w - r, y + h - r, r, 0, 1.5708)
    c.arc(x + r, y + h - r, r, 1.5708, 3.1416)
    c.arc(x + r, y + r, r, 3.1416, 4.7124)
    c.close_path()


def star(c, cx, cy, r):
    import math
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
    k = 0.76 if maskable else 1.0
    c.translate(256 * (1 - k), 256 * (1 - k))
    c.scale(k, k)
    # five bars of a growing streak, done days in green, one miss in dim blue
    heights = [70, 110, 60, 170, 230]
    cols = [GREEN, GREEN, DIM, GREEN, GREEN]
    for i, (h, col) in enumerate(zip(heights, cols)):
        x = 78 + i * 62
        rrect(c, x, 420 - h, 44, h, 12)
        c.set_source_rgb(*col)
        c.fill()
    c.set_source_rgb(*GOLD)
    star(c, 390, 130, 70)
    c.fill()
    s.write_to_png(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, OUT / "icon-192.png")
    draw(512, OUT / "icon-512.png")
    draw(512, OUT / "icon-maskable-512.png", maskable=True)
    draw(180, OUT / "apple-touch-icon.png")
    print("icons written")
