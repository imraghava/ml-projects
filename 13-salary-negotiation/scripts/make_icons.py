"""Draws the app icons (web/icons/*.png) with cairo."""

from pathlib import Path

import cairocffi as cairo

OUT = Path(__file__).resolve().parents[1] / "web" / "icons"
TEAL, DARK, CREAM, GOLD = (0.059, 0.463, 0.431), (0.059, 0.239, 0.227), (0.96, 0.953, 0.933), (0.98, 0.75, 0.25)


def rrect(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -1.5708, 0)
    c.arc(x + w - r, y + h - r, r, 0, 1.5708)
    c.arc(x + r, y + h - r, r, 1.5708, 3.1416)
    c.arc(x + r, y + r, r, 3.1416, 4.7124)
    c.close_path()


def draw(size, path, maskable=False, rounded=True):
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    c = cairo.Context(s)
    c.scale(size / 512, size / 512)
    g = cairo.LinearGradient(0, 0, 512, 512)
    g.add_color_stop_rgb(0, *TEAL)
    g.add_color_stop_rgb(1, *DARK)
    if maskable or not rounded:
        c.rectangle(0, 0, 512, 512)
    else:
        rrect(c, 0, 0, 512, 512, 112)
    c.set_source(g)
    c.fill()
    k = 0.78 if maskable else 1.0
    c.translate(256 * (1 - k), 256 * (1 - k))
    c.scale(k, k)
    # two speech bubbles: the boss (cream) and you (gold)
    c.set_source_rgb(*CREAM)
    rrect(c, 70, 110, 270, 180, 46)
    c.fill()
    c.move_to(120, 280)
    c.line_to(100, 345)
    c.line_to(175, 285)
    c.fill()
    c.set_source_rgb(*GOLD)
    rrect(c, 200, 240, 245, 165, 44)
    c.fill()
    c.move_to(390, 395)
    c.line_to(415, 450)
    c.line_to(335, 400)
    c.fill()
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    c.set_font_size(150)
    c.set_source_rgb(*DARK)
    e = c.text_extents("$")
    c.move_to(205 - e[4] / 2 - e[0], 200 - (e[1] + e[3] / 2))
    c.show_text("$")
    # an upward arrow in your bubble
    c.set_source_rgb(*DARK)
    c.set_line_width(26)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.move_to(262, 365)
    c.line_to(310, 315)
    c.line_to(340, 340)
    c.line_to(392, 285)
    c.stroke()
    c.move_to(350, 280)
    c.line_to(395, 280)
    c.line_to(395, 325)
    c.stroke()
    s.write_to_png(str(OUT / path))


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    draw(192, "icon-192.png")
    draw(512, "icon-512.png")
    draw(512, "icon-maskable-512.png", maskable=True)
    draw(180, "apple-touch-icon.png", rounded=False)
    print("icons written")
