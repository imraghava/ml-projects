"""Shared toolkit for the portfolio demo videos (1280x720, 30 fps, H.264 + GIF preview).

Each project's demo/make_video.py defines its scenes with these helpers and calls ``main``:

    python make_video.py          # renders demo.mp4 + demo.gif next to the script
    python make_video.py stills   # one PNG per scene, for checking the layout
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
import sys
from collections.abc import Callable

import cairocffi as cairo

W, H, FPS = 1280, 720, 30
BG = (0.043, 0.071, 0.125)
PANEL = (0.075, 0.110, 0.180)
TERM = (0.03, 0.05, 0.09)
LINE = (0.18, 0.23, 0.32)
WHITE = (0.96, 0.97, 0.99)
MUTED = (0.60, 0.65, 0.73)
BLUE = (0.231, 0.510, 0.965)
SKY = (0.58, 0.77, 0.99)
GREEN = (0.133, 0.773, 0.369)
AMBER = (0.961, 0.620, 0.043)
RED = (0.937, 0.267, 0.267)
GRAY = (0.45, 0.49, 0.56)
SANS, MONO = "Inter", "DejaVu Sans Mono"
AUTHOR = "Raghava Mahankali"
REPO = "github.com/imraghava/ml-projects"
FADE = 0.35

PROJECT = {"name": ""}  # set by main(); used in the footer


def ease(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def appear(t: float, start: float, dur: float = 0.5) -> float:
    return ease((t - start) / dur)


def text(c, s, x, y, size, color=WHITE, alpha=1.0, weight="normal", align="left", font=SANS, dy=0.0):
    if alpha <= 0:
        return 0
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    w = c.text_extents(s)[4]
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    c.set_source_rgba(*color, alpha)
    c.move_to(x, y + dy)
    c.show_text(s)
    return w


def measure(c, s, size, weight="normal", font=SANS) -> float:
    c.select_font_face(font, cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size)
    return c.text_extents(s)[4]


def fit_size(c, s, size, max_w, weight="bold", font=SANS) -> float:
    """Largest font size <= size at which s fits in max_w pixels."""
    w = measure(c, s, size, weight, font)
    return size if w <= max_w else size * max_w / w


def rrect(c, x, y, w, h, r, fill=None, alpha=1.0, stroke=None, lw=1.5):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    c.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    c.close_path()
    if fill:
        c.set_source_rgba(*fill, alpha)
        c.fill_preserve() if stroke else c.fill()
    if stroke:
        c.set_source_rgba(*stroke, alpha)
        c.set_line_width(lw)
        c.stroke()


def dot(c, x, y, r, color, alpha=1.0):
    c.set_source_rgba(*color, alpha)
    c.arc(x, y, r, 0, 2 * math.pi)
    c.fill()


def arrow(c, x1, y1, x2, y2, a, color=MUTED):
    c.set_source_rgba(*color, a)
    c.set_line_width(2)
    c.move_to(x1, y1)
    c.line_to(x2, y2)
    c.stroke()
    ang = math.atan2(y2 - y1, x2 - x1)
    c.move_to(x2, y2)
    c.line_to(x2 - 10 * math.cos(ang - 0.45), y2 - 10 * math.sin(ang - 0.45))
    c.line_to(x2 - 10 * math.cos(ang + 0.45), y2 - 10 * math.sin(ang + 0.45))
    c.close_path()
    c.fill()


def header(c, t, kicker, title):
    a = appear(t, 0.1)
    text(c, kicker, 80, 78, 15, BLUE, a, "bold")
    text(c, title, 80, 122, 36, WHITE, a, "bold", dy=(1 - a) * 12)


def footer(c):
    text(c, PROJECT["name"], 80, 690, 13, MUTED, 0.8)
    text(c, REPO, W - 80, 690, 13, MUTED, 0.8, align="right")


_imgs: dict[str, cairo.ImageSurface] = {}


def image(c, path, x, y, h=None, w=None, alpha=1.0, frame=True):
    """Draw a PNG scaled to height h (or width w); returns drawn (w, h)."""
    if path not in _imgs:
        _imgs[path] = cairo.ImageSurface.create_from_png(path)
    s = _imgs[path]
    sc = (h / s.get_height()) if h else (w / s.get_width())
    dw, dh = s.get_width() * sc, s.get_height() * sc
    if frame:
        rrect(c, x - 6, y - 6, dw + 12, dh + 12, 10, (1, 1, 1), alpha)
    c.save()
    c.translate(x, y)
    c.scale(sc, sc)
    c.set_source_surface(s, 0, 0)
    c.paint_with_alpha(alpha)
    c.restore()
    return dw, dh


# ------------------------------------------------------------------ scene builders
def title_scene(kicker: str, title: str, lines: list[str], role: str = "AI Engineer") -> Callable:
    def scene(c, t):
        text(c, kicker, W / 2, 245, 16, BLUE, appear(t, 0.2, 0.8), "bold", "center")
        a1 = appear(t, 0.5, 0.8)
        text(c, title, W / 2, 325, 56, WHITE, a1, "bold", "center", dy=(1 - a1) * 16)
        a2 = appear(t, 1.2, 0.8)
        for i, ln in enumerate(lines):
            text(c, ln, W / 2, 390 + i * 34, 23, MUTED, a2, align="center")
        a3 = appear(t, 2.0, 0.8)
        y = 390 + len(lines) * 34 + 40
        c.set_source_rgba(*BLUE, a3)
        c.rectangle(W / 2 - 40, y - 30, 80, 3)
        c.fill()
        text(c, f"{AUTHOR}  ·  {role}", W / 2, y + 18, 20, WHITE, a3, align="center")

    return scene


def bullets_scene(kicker, title, points: list[tuple[str, tuple]], goal: str | None = None) -> Callable:
    def scene(c, t):
        header(c, t, kicker, title)
        for i, (p, col) in enumerate(points):
            ai = appear(t, 0.7 + i * 0.55)
            y = 225 + i * 82
            rrect(c, 80, y - 40, 1120, 62, 12, PANEL, ai)
            dot(c, 116, y - 9, 8, col, ai)
            text(c, p, 144, y, 23, WHITE, ai, dy=(1 - ai) * 8)
        if goal:
            text(c, goal, 80, 225 + len(points) * 82 + 20, 22, GREEN, appear(t, 0.9 + len(points) * 0.55), "bold")
        footer(c)

    return scene


def flow_scene(kicker, title, boxes: list[tuple[str, str, tuple]]) -> Callable:
    """Up to six boxes in a 3 x 2 snake: (title, two-line subtitle with \\n, accent colour)."""

    def scene(c, t):
        header(c, t, kicker, title)
        bw, bh = 330, 150
        xs, ys = [80, 475, 870], [190, 430]
        for i, (bt, sub, col) in enumerate(boxes):
            ai = appear(t, 0.6 + i * 0.6)
            x, y = xs[i % 3], ys[i // 3]
            rrect(c, x, y + (1 - ai) * 12, bw, bh, 14, PANEL, ai, stroke=LINE if col == WHITE else col, lw=2)
            text(c, f"{i + 1:02d}", x + 24, y + 42, 15, BLUE, ai, "bold", font=MONO)
            text(c, bt, x + 64, y + 42, 21, col, ai, "bold")
            for j, ln in enumerate(sub.split("\n")):
                text(c, ln, x + 24, y + 86 + j * 28, 18, MUTED, ai)
            if i < len(boxes) - 1:
                na = appear(t, 0.6 + (i + 1) * 0.6)
                if i == 2:
                    mid = (ys[0] + bh + ys[1]) / 2
                    c.set_source_rgba(*MUTED, na)
                    c.set_line_width(2)
                    c.move_to(xs[2] + bw / 2, ys[0] + bh + 6)
                    c.line_to(xs[2] + bw / 2, mid)
                    c.line_to(xs[0] + bw / 2, mid)
                    c.stroke()
                    arrow(c, xs[0] + bw / 2, mid, xs[0] + bw / 2, ys[1] - 6, na)
                else:
                    arrow(c, x + bw + 8, y + bh / 2, x + bw + 57, y + bh / 2, na)
        footer(c)

    return scene


def terminal_scene(kicker, title, lines: list[tuple[float, str, str]], note: str | None = None) -> Callable:
    """lines: (start_time, kind in {cmd, out, ok, warn}, text). Commands are typed out."""

    def scene(c, t):
        header(c, t, kicker, title)
        a = appear(t, 0.3)
        rrect(c, 80, 160, 1120, 470, 14, TERM, a, stroke=LINE)
        for i, col in enumerate([RED, AMBER, GREEN]):
            dot(c, 108 + i * 22, 186, 6, col, a * 0.9)
        y = 232
        for start, kind, ln in lines:
            if t < start:
                break
            if kind == "cmd":
                shown = ln[: int(min(len(ln), (t - start) * 34))]
                text(c, "$", 108, y, 17, GREEN, 1, "bold", font=MONO)
                text(c, shown, 128, y, 17, WHITE, 1, font=MONO)
            else:
                col = {"ok": GREEN, "warn": AMBER, "out": MUTED}[kind]
                text(c, ln, 108, y, 16, col, appear(t, start, 0.25), font=MONO)
            y += 31
        if note:
            ac = appear(t, lines[-1][0] + 0.8)
            rrect(c, 80, 642, 1120, 34, 8, PANEL, ac)
            text(c, note, W / 2, 665, 16, AMBER, ac, "bold", "center")
        footer(c)

    return scene


def bars_scene(kicker, title, subtitle, rows: list[tuple[str, float, tuple]], fmt: Callable[[float], str],
               vmax: float, callout: tuple[str, str, str] | None = None) -> Callable:
    """Animated horizontal bars. callout = (big number, line 1, line 2)."""

    def scene(c, t):
        header(c, t, kicker, title)
        text(c, subtitle, 80, 190, 18, MUTED, appear(t, 0.4), "bold")
        top = 215
        step = min(74, (290 if callout else 440) / max(len(rows), 1))
        for i, (name, v, col) in enumerate(rows):
            ai = appear(t, 0.6 + i * 0.15)
            y = top + i * step
            hl = col in (BLUE, GREEN)
            text(c, name, 80, y + 30, 19, WHITE if hl else MUTED, ai, "bold" if hl else "normal")
            g = appear(t, 0.9 + i * 0.15, 1.2)
            bw = 640 * (v / vmax) * g
            rrect(c, 420, y + 6, max(bw, 8), 36, 6, col, ai)
            text(c, fmt(v * g), 420 + bw + 14, y + 32, 19, WHITE, ai * g, "bold", font=MONO)
        if callout:
            k = appear(t, 2.8, 0.7)
            rrect(c, 80, 520, 1120, 120, 14, PANEL, k)
            text(c, callout[0], 112, 595, 50, GREEN, k, "bold")
            off = 112 + measure(c, callout[0], 50, "bold") + 28
            text(c, callout[1], off, 576, 21, WHITE, k)
            text(c, callout[2], off, 610, 18, MUTED, k)
        footer(c)

    return scene


def stats_scene(kicker, title, cards: list[tuple[str, str, tuple]], note: str | None = None) -> Callable:
    """Up to four big-number cards: (value, label with \\n, colour)."""

    def scene(c, t):
        header(c, t, kicker, title)
        n = len(cards)
        gap = 20
        cw = (1120 - gap * (n - 1)) / n
        for i, (v, label, col) in enumerate(cards):
            ai = appear(t, 0.6 + i * 0.4)
            x = 80 + i * (cw + gap)
            rrect(c, x, 190, cw, 270, 16, PANEL, ai, stroke=col, lw=2)
            size = fit_size(c, v, 58 if n <= 3 else 48, cw - 36)
            text(c, v, x + cw / 2, 305, size, col, ai, "bold", "center")
            for j, ln in enumerate(label.split("\n")):
                text(c, ln, x + cw / 2, 365 + j * 29, 19, WHITE, ai, align="center")
        if note:
            text(c, note, 80, 530, 21, WHITE, appear(t, 0.8 + n * 0.4), "bold")
        footer(c)

    return scene


def figure_scene(kicker, title, paths: list[str], caption: str | None = None, height: int = 430) -> Callable:
    def scene(c, t):
        header(c, t, kicker, title)
        widths = []
        for p in paths:
            if p not in _imgs:
                _imgs[p] = cairo.ImageSurface.create_from_png(p)
            s = _imgs[p]
            widths.append(s.get_width() * height / s.get_height())
        scale = min(1.0, (1120 - 30 * (len(paths) - 1)) / sum(widths))
        x = (W - (sum(widths) * scale + 30 * (len(paths) - 1))) / 2
        top = 165 + max(0, (440 - height * scale) / 2)  # centre short images in the space above the caption
        for i, p in enumerate(paths):
            a = appear(t, 0.5 + i * 0.5)
            dw, _ = image(c, p, x, top, h=height * scale, alpha=a)
            x += dw + 30
        if caption:
            ac = appear(t, 1.6)
            rrect(c, 80, 625, 1120, 46, 10, PANEL, ac)
            text(c, caption, W / 2, 655, 18, GREEN, ac, "bold", "center")

    return scene


def frames_scene(kicker, title, frame_paths: list[str], seconds_per_frame: float, caption: str | None = None,
                 height: int = 420, start: float = 0.6) -> Callable:
    """Play a sequence of real UI screenshots (e.g. recorded with Playwright) as an animation."""

    def scene(c, t):
        header(c, t, kicker, title)
        i = int(max(0.0, t - start) / seconds_per_frame)
        path = frame_paths[min(i, len(frame_paths) - 1)]
        if path not in _imgs:
            _imgs[path] = cairo.ImageSurface.create_from_png(path)
        s = _imgs[path]
        w = s.get_width() * height / s.get_height()
        scale = min(1.0, 1120 / w)
        image(c, path, (W - w * scale) / 2, 165 + (440 - height * scale) / 2, h=height * scale,
              alpha=appear(t, 0.2, 0.4))
        if caption:
            ac = appear(t, 1.0)
            rrect(c, 80, 625, 1120, 46, 10, PANEL, ac)
            text(c, caption, W / 2, 655, 18, GREEN, ac, "bold", "center")
        footer(c)

    return scene


def chips_scene(kicker, title, chips: list[tuple[str, tuple]], points: list[str]) -> Callable:
    def scene(c, t):
        header(c, t, kicker, title)
        for i, (n, col) in enumerate(chips):
            ai = appear(t, 0.5 + i * 0.1)
            x, y = 80 + (i % 4) * 285, 168 + (i // 4) * 92
            rrect(c, x, y + (1 - ai) * 10, 265, 70, 12, PANEL, ai, stroke=col, lw=2)
            text(c, n, x + 132, y + 43, 17, WHITE, ai, "bold", "center")
        y0 = 168 + ((len(chips) + 3) // 4) * 92 + 50
        for j, p in enumerate(points):
            aj = appear(t, 2.0 + j * 0.45)
            dot(c, 92, y0 + j * 44 - 7, 5, GREEN, aj)
            text(c, p, 110, y0 + j * 44, 19, WHITE, aj)
        footer(c)

    return scene


def outro_scene(commands: list[str], links: list[tuple[str, tuple]], label: str = "TRY IT") -> Callable:
    def scene(c, t):
        a = appear(t, 0.2)
        text(c, label, W / 2, 120, 16, BLUE, a, "bold", "center")
        h = 60 + 44 * len(commands)
        rrect(c, 200, 145, 880, h, 14, TERM, a, stroke=LINE)
        for i, cm in enumerate(commands):
            ai = appear(t, 0.5 + i * 0.25)
            text(c, "$", 232, 196 + i * 44, 17, GREEN, ai, "bold", font=MONO)
            text(c, cm, 256, 196 + i * 44, 17, WHITE, ai, font=MONO)
        y = 145 + h + 70
        a2 = appear(t, 1.8, 0.8)
        text(c, AUTHOR, W / 2, y, 32, WHITE, a2, "bold", "center")
        text(c, "AI Engineer  ·  Lead Full Stack .NET Developer", W / 2, y + 36, 19, MUTED, a2, align="center")
        a3 = appear(t, 2.4, 0.8)
        for i, (ln, col) in enumerate(links):
            text(c, ln, W / 2, y + 88 + i * 36, 20, col, a3, "bold", "center")

    return scene


# ------------------------------------------------------------------ rendering
def _frame(fn, t, dur):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    c = cairo.Context(surf)
    c.set_source_rgb(*BG)
    c.paint()
    fn(c, t)
    f = min(1.0, t / FADE, (dur - t) / FADE)
    if f < 1:
        c.set_source_rgba(0, 0, 0, 1 - max(f, 0))
        c.paint()
    return surf


def _render_scene(path, fn, dur):
    tmp = path + ".tmp.mp4"
    p = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp],
        stdin=subprocess.PIPE)
    for i in range(int(round(dur * FPS))):
        p.stdin.write(bytes(_frame(fn, i / FPS, dur).get_data()))
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {path}")
    os.replace(tmp, path)


def main(scenes: list[tuple[str, Callable, float]], out_dir: str, project_name: str) -> None:
    PROJECT["name"] = project_name
    if sys.argv[1:] == ["stills"]:
        for name, fn, dur in scenes:
            _frame(fn, dur - 0.6, dur).write_to_png(os.path.join(out_dir, f"still_{name}.png"))
        return
    work = os.path.join(out_dir, "scenes")
    os.makedirs(work, exist_ok=True)
    for name, fn, dur in scenes:
        _render_scene(os.path.join(work, f"{name}.mp4"), fn, dur)
    listing = os.path.join(work, "list.txt")
    with open(listing, "w") as fh:
        fh.writelines(f"file '{name}.mp4'\n" for name, _, _ in scenes)
    mp4 = os.path.join(out_dir, "demo.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy",
                    "-movflags", "+faststart", mp4], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-vf",
                    "fps=10,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];"
                    "[b][p]paletteuse=dither=bayer:bayer_scale=4:diff_mode=rectangle",
                    os.path.join(out_dir, "demo.gif")], check=True)
    shutil.rmtree(work)
    print(f"wrote {mp4}")
