"""Featured image for the MidwayThoughts post 'Is AI Changing Our Brains?' (1600x900)."""
import math, random
import cairocffi as cairo
from PIL import Image

W, H = 1600, 900
s = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
c = cairo.Context(s)
g = cairo.LinearGradient(0, 0, W, H)
g.add_color_stop_rgb(0, 0.05, 0.08, 0.18)
g.add_color_stop_rgb(1, 0.10, 0.05, 0.20)
c.set_source(g); c.paint()

# brain silhouette: two lobes made of a network of nodes; left half organic (warm), right half circuit (cool)
cx, cy, rx, ry = 1110, 450, 330, 270
random.seed(7)
pts = []
while len(pts) < 170:
    x = random.uniform(cx - rx, cx + rx); y = random.uniform(cy - ry, cy + ry)
    nx, ny = (x - cx) / rx, (y - cy) / ry
    bump = 0.08 * math.sin(6 * math.atan2(ny, nx))
    if nx * nx + ny * ny < (0.92 + bump) ** 2 and abs(x - cx) > 10:
        pts.append((x, y))
warm, cool = (0.98, 0.70, 0.35), (0.35, 0.80, 0.98)
for i, (x1, y1) in enumerate(pts):
    for x2, y2 in pts[i + 1:]:
        d = math.hypot(x2 - x1, y2 - y1)
        if d < 70 and (x1 < cx) == (x2 < cx):
            col = warm if x1 < cx else cool
            c.set_source_rgba(*col, 0.35 * (1 - d / 70))
            c.set_line_width(1.6)
            if x1 < cx:
                c.move_to(x1, y1); c.curve_to((x1 + x2) / 2, y1, (x1 + x2) / 2, y2, x2, y2)
            else:
                c.move_to(x1, y1); c.line_to(x2, y1); c.line_to(x2, y2)
            c.stroke()
for x, y in pts:
    col = warm if x < cx else cool
    c.set_source_rgba(*col, 0.95)
    if x < cx:
        c.arc(x, y, 4.5, 0, 2 * math.pi)
    else:
        c.rectangle(x - 4, y - 4, 8, 8)
    c.fill()
# outline and the dividing line
c.set_line_width(3)
for side, col in ((-1, warm), (1, cool)):
    c.save(); c.rectangle(cx if side > 0 else cx - rx - 40, 0, rx + 40, H); c.clip()
    c.set_source_rgba(*col, 0.8)
    for k in range(361):
        a = math.radians(k)
        r = 0.95 + 0.08 * math.sin(6 * a)
        x, y = cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)
        (c.move_to if k == 0 else c.line_to)(x, y)
    c.close_path(); c.stroke(); c.restore()
c.set_source_rgba(1, 1, 1, 0.5); c.set_dash([10, 10]); c.move_to(cx, cy - ry - 20); c.line_to(cx, cy + ry + 20); c.stroke(); c.set_dash([])

def text(t, x, y, size, col, bold=True):
    c.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); c.set_source_rgb(*col); c.move_to(x, y); c.show_text(t)

text("MIDWAY THOUGHTS", 90, 150, 26, (0.6, 0.7, 0.9))
text("Is AI changing", 90, 300, 84, (0.97, 0.97, 1))
text("our brains?", 90, 395, 84, warm)
text("What the research actually says", 90, 470, 36, (0.75, 0.8, 0.9), bold=False)
text("Memory · Learning · Critical thinking · Loneliness", 90, 760, 26, (0.6, 0.7, 0.9), bold=False)
s.write_to_png("cover.png")
Image.open("cover.png").convert("RGB").save("ai-and-the-brain-cover.jpg", quality=90)
print("ok")
