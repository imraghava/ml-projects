"""Draws the app icons (app/web/icons/*.png) with cairo: a red gift box with a gold ribbon on pine green."""

from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "app" / "web" / "icons"
PINE, DEEP, BERRY, BERRY_D, GOLD = (0.06, 0.165, 0.133), (0.035, 0.10, 0.08), (0.85, 0.26, 0.31), (0.70, 0.18, 0.23), (0.95, 0.76, 0.31)


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -1.5708, 0)
    c.arc(x + w - r, y + h - r, r, 0, 1.5708)
    c.arc(x + r, y + h - r, r, 1.5708, 3.1416)
    c.arc(x + r, y + r, r, 3.1416, 4.7124)
    c.close_path()


def draw(size, path, maskable=False):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(s)
    c.scale(size / 512, size / 512)
    g = cairo.LinearGradient(0, 0, 512, 512)
    g.add_color_stop_rgb(0, *PINE)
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
    # box and lid
    rrect(c, 120, 232, 272, 196, 22)
    c.set_source_rgb(*BERRY)
    c.fill()
    rrect(c, 100, 178, 312, 74, 20)
    c.set_source_rgb(*BERRY_D)
    c.fill()
    # ribbon
    c.set_source_rgb(*GOLD)
    c.rectangle(232, 178, 48, 250)
    c.fill()
    # bow: two loops
    for sx in (-1, 1):
        c.save()
        c.translate(256, 170)
        c.scale(sx, 1)
        c.move_to(0, 0)
        c.curve_to(30, -80, 120, -70, 92, -12)
        c.curve_to(80, 12, 30, 8, 0, 0)
        c.close_path()
        c.fill()
        c.restore()
    c.arc(256, 172, 20, 0, 6.2832)
    c.fill()
    s.write_to_png(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, OUT / "icon-192.png")
    draw(512, OUT / "icon-512.png")
    draw(512, OUT / "icon-maskable-512.png", maskable=True)
    draw(180, OUT / "apple-touch-icon.png")
    print("icons written")
