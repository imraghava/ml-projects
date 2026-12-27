"""Draws the app icons (web/public/icons/*.png) with cairo: two price tags, blue and orange, on deep navy."""

import math
from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "web" / "public" / "icons"
NAVY, DEEP = (0.12, 0.18, 0.34), (0.043, 0.071, 0.125)
BLUE, ORANGE, WHITE = (0.31, 0.56, 0.97), (0.95, 0.62, 0.22), (0.97, 0.98, 1.0)


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    c.close_path()


def tag(c, cx, cy, angle, color, label):
    c.save()
    c.translate(cx, cy)
    c.rotate(angle)
    w, h = 230, 120
    c.move_to(-w / 2, -h / 2 + 16)
    c.arc(-w / 2 + 16, -h / 2 + 16, 16, math.pi, 1.5 * math.pi)
    c.line_to(w / 2 - 50, -h / 2)
    c.line_to(w / 2, 0)
    c.line_to(w / 2 - 50, h / 2)
    c.line_to(-w / 2 + 16, h / 2)
    c.arc(-w / 2 + 16, h / 2 - 16, 16, 0.5 * math.pi, math.pi)
    c.close_path()
    c.set_source_rgb(*color)
    c.fill()
    c.arc(w / 2 - 46, 0, 11, 0, 2 * math.pi)
    c.set_source_rgb(*DEEP)
    c.fill()
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(64)
    e = c.text_extents(label)
    c.move_to(-28 - e[4] / 2, e[3] / 2 - 4)
    c.set_source_rgb(*WHITE)
    c.show_text(label)
    c.restore()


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
    k = 0.74 if maskable else 0.95
    c.translate(256 * (1 - k), 256 * (1 - k))
    c.scale(k, k)
    tag(c, 236, 196, -0.32, BLUE, "$")
    tag(c, 276, 330, 0.18, ORANGE, "$")
    s.write_to_png(str(path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, OUT / "icon-192.png")
    draw(512, OUT / "icon-512.png")
    draw(512, OUT / "icon-maskable-512.png", maskable=True)
    draw(180, OUT / "apple-touch-icon.png")
    print("icons written to", OUT)
