"""Render the project demo video (demo.mp4), one clip per scene.

Usage (from this folder, after `loan-recovery train` has written reports/):
    pip install cairocffi        # plus ffmpeg on PATH
    python make_video.py         # renders scenes/, then join them:
    ls scenes/*.mp4 | sed 's/.*/file &/' > list.txt
    ffmpeg -f concat -safe 0 -i list.txt -c copy demo.mp4
"""

import math
import os
import subprocess
import sys

import cairocffi as cairo

W, H, FPS = 1280, 720, 30
HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "reports", "figures")
OUT = os.path.join(HERE, "scenes")
os.makedirs(OUT, exist_ok=True)

BG = (0.043, 0.071, 0.125)
PANEL = (0.075, 0.110, 0.180)
LINE = (0.18, 0.23, 0.32)
WHITE = (0.96, 0.97, 0.99)
MUTED = (0.60, 0.65, 0.73)
BLUE = (0.231, 0.510, 0.965)
GREEN = (0.133, 0.773, 0.369)
AMBER = (0.961, 0.620, 0.043)
RED = (0.937, 0.267, 0.267)
GRAY = (0.45, 0.49, 0.56)
SANS, MONO = "Inter", "DejaVu Sans Mono"


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def appear(t, start, dur=0.5):
    return ease((t - start) / dur)


def text(c, s, x, y, size, color=WHITE, alpha=1.0, weight="normal", align="left", font=SANS, dy=0.0):
    if alpha <= 0:
        return 0
    c.select_font_face(
        font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if weight == "bold" else cairo.FONT_WEIGHT_NORMAL
    )
    c.set_font_size(size)
    ext = c.text_extents(s)
    w = ext[4]
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    c.set_source_rgba(*color, alpha)
    c.move_to(x, y + dy)
    c.show_text(s)
    return w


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


def header(c, t, kicker, title):
    a = appear(t, 0.1)
    text(c, kicker, 80, 78, 15, BLUE, a, "bold")
    text(c, title, 80, 122, 38, WHITE, a, "bold", dy=(1 - a) * 12)


def footer(c):
    text(c, "Smart Loan Recovery System", 80, 690, 13, MUTED, 0.8)
    text(c, "github.com/imraghava/ml-projects", W - 80, 690, 13, MUTED, 0.8, align="right")


def arrow(c, x1, y1, x2, y2, a):
    c.set_source_rgba(*MUTED, a)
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


# ---------------------------------------------------------------- scenes
def s_title(c, t):
    a = appear(t, 0.2, 0.8)
    text(c, "PORTFOLIO PROJECT 03  ·  MACHINE LEARNING", W / 2, 250, 16, BLUE, a, "bold", "center")
    text(
        c,
        "Smart Loan Recovery System",
        W / 2,
        330,
        60,
        WHITE,
        appear(t, 0.5, 0.8),
        "bold",
        "center",
        dy=(1 - appear(t, 0.5, 0.8)) * 16,
    )
    a2 = appear(t, 1.2, 0.8)
    text(c, "Predict who will default, then choose the most cost-effective", W / 2, 392, 24, MUTED, a2, align="center")
    text(c, "way to recover every loan.", W / 2, 426, 24, MUTED, a2, align="center")
    a3 = appear(t, 2.0, 0.8)
    c.set_source_rgba(*BLUE, a3)
    c.rectangle(W / 2 - 40, 470, 80, 3)
    c.fill()
    text(c, "Raghava Mahankali  ·  AI Engineer", W / 2, 520, 20, WHITE, a3, align="center")


def s_problem(c, t):
    header(c, t, "THE PROBLEM", "Collections teams escalate by one number")
    a = appear(t, 0.6)
    rrect(c, 80, 165, 520, 430, 14, PANEL, a)
    text(c, "Typical rule: days past due (DPD)", 108, 205, 19, WHITE, a, "bold")
    rows = [
        ("1–29 DPD", "Auto reminder"),
        ("30–59 DPD", "Agent call"),
        ("60–119 DPD", "Field visit"),
        ("120+ DPD", "Legal notice"),
    ]
    for i, (k, v) in enumerate(rows):
        ai = appear(t, 1.0 + i * 0.3)
        y = 245 + i * 80
        rrect(c, 108, y, 464, 62, 10, (0.11, 0.15, 0.23), ai)
        text(c, k, 130, y + 39, 20, MUTED, ai, font=MONO)
        arrow(c, 300, y + 32, 350, y + 32, ai)
        text(c, v, 370, y + 39, 20, WHITE, ai, "bold")
    pts = [
        ("Ignores how likely the borrower is to default", RED),
        ("Ignores how much money is actually at stake", RED),
        ("Spends on low-risk loans, under-chases high-value ones", AMBER),
    ]
    for i, (p, col) in enumerate(pts):
        ai = appear(t, 2.6 + i * 0.7)
        y = 250 + i * 110
        c.set_source_rgba(*col, ai)
        c.arc(668, y - 8, 7, 0, 2 * math.pi)
        c.fill()
        words = p.split(" ")
        half = len(words) // 2 + 1
        text(c, " ".join(words[:half]), 690, y, 23, WHITE, ai, dy=(1 - ai) * 8)
        text(c, " ".join(words[half:]), 690, y + 32, 23, WHITE, ai, dy=(1 - ai) * 8)
    footer(c)


def s_approach(c, t):
    header(c, t, "THE APPROACH", "From raw loan data to an action for every borrower")
    boxes = [
        ("Loan portfolio", "20,000 loans · 17 fields", WHITE),
        ("Feature engineering", "loan-to-income, coverage,\npayment burden, DPD flags", WHITE),
        ("Two candidate models", "Logistic regression vs\nXGBoost + calibration", WHITE),
        ("5-fold CV selection", "champion picked by\nPR-AUC, not assumption", WHITE),
        ("Calibrated P(default)", "a probability you can\nmultiply by dollars", WHITE),
        ("Decision engine", "best expected-value\naction per borrower", GREEN),
    ]
    bw, bh = 330, 150
    xs = [80, 475, 870]
    ys = [190, 430]
    for i, (title, sub, col) in enumerate(boxes):
        ai = appear(t, 0.6 + i * 0.75)
        x, y = xs[i % 3], ys[i // 3]
        rrect(c, x, y + (1 - ai) * 12, bw, bh, 14, PANEL, ai, stroke=BLUE if col == GREEN else LINE, lw=2)
        text(c, f"{i + 1:02d}", x + 24, y + 42, 15, BLUE, ai, "bold", font=MONO)
        text(c, title, x + 64, y + 42, 21, col, ai, "bold")
        for j, line in enumerate(sub.split("\n")):
            text(c, line, x + 24, y + 86 + j * 28, 18, MUTED, ai)
        if i < 5:
            na = appear(t, 0.6 + (i + 1) * 0.75)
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
                xx = x + bw + 8
                arrow(c, xx, y + bh / 2, xx + 49, y + bh / 2, na)
    footer(c)


TERM = [
    (0.6, "cmd", "$ loan-recovery train"),
    (1.8, "out", "INFO  Train 15,000 rows · test 5,000 rows · default rate 9.8%"),
    (2.4, "out", "INFO  CV PR-AUC  logistic regression 0.501 | XGBoost 0.470"),
    (3.0, "ok", "INFO  Champion: logistic regression"),
    (3.6, "ok", "INFO  Net value uplift vs rule-based collections: +43.6%"),
    (4.6, "cmd", "$ pytest -q"),
    (5.6, "ok", "...........                                   11 passed"),
    (6.6, "cmd", "$ loan-recovery predict new_loans.csv"),
]
PRED = [
    ("L000004", "$9,080", "90", "0.25", "Field visit", "Field visit"),
    ("L000010", "$9,953", "0", "0.06", "No action", "Agent call"),
    ("L000016", "$428", "31", "0.22", "Agent call", "Auto reminder"),
    ("L000000", "$554", "18", "0.03", "Auto reminder", "No action"),
]


def s_terminal(c, t):
    header(c, t, "LIVE RUN", "Train, test and score new loans from the command line")
    a = appear(t, 0.3)
    rrect(c, 80, 160, 1120, 500, 14, (0.03, 0.05, 0.09), a, stroke=LINE)
    for i, col in enumerate([RED, AMBER, GREEN]):
        c.set_source_rgba(*col, a * 0.9)
        c.arc(108 + i * 22, 186, 6, 0, 2 * math.pi)
        c.fill()
    y = 232
    for start, kind, line in TERM:
        if t < start:
            break
        if kind == "cmd":
            n = int(min(len(line), (t - start) * 32))
            shown = line[:n]
            text(c, shown[:1], 108, y, 18, GREEN, 1, "bold", font=MONO)
            text(c, shown[1:], 108 + 11, y, 18, WHITE, 1, font=MONO)
        else:
            text(c, line, 108, y, 17, GREEN if kind == "ok" else MUTED, appear(t, start, 0.25), font=MONO)
        y += 34
    if t > 7.6:
        cols = [108, 230, 340, 410, 520, 720]
        heads = ["loan", "balance", "DPD", "P(def)", "rule says", "model says"]
        ty = y + 8
        for x, hd in zip(cols, heads, strict=True):
            text(c, hd, x, ty, 15, MUTED, appear(t, 7.6, 0.3), "bold", font=MONO)
        for r, row in enumerate(PRED):
            ar = appear(t, 7.9 + r * 0.35, 0.3)
            ry = ty + 32 + r * 30
            for k, (x, v) in enumerate(zip(cols, row, strict=True)):
                col = WHITE
                if k == 5:
                    col = GREEN if row[4] == row[5] else AMBER
                text(c, v, x, ry, 16, col, ar, "bold" if k == 5 else "normal", font=MONO)
        if t > 9.6:
            an = appear(t, 9.6)
            text(c, "◀ amber = model overrides", 920, ty + 32 + 30, 16, AMBER, an, "bold")
            text(c, "the DPD rule because the", 944, ty + 32 + 56, 16, AMBER, an)
            text(c, "money at stake says so", 944, ty + 32 + 82, 16, AMBER, an)
    footer(c)


_imgs = {}


def img(name):
    if name not in _imgs:
        _imgs[name] = cairo.ImageSurface.create_from_png(f"{FIG}/{name}.png")
    return _imgs[name]


def s_models(c, t):
    header(c, t, "MODEL EVALUATION", "Held-out test set, used once")
    cards = [("ROC-AUC", "0.847"), ("PR-AUC", "0.502"), ("KS", "0.548"), ("Brier", "0.066")]
    for i, (k, v) in enumerate(cards):
        ai = appear(t, 0.5 + i * 0.25)
        x = 80 + i * 285
        rrect(c, x, 152, 265, 92, 12, PANEL, ai, stroke=LINE)
        text(c, k, x + 22, 186, 15, MUTED, ai, "bold")
        text(c, v, x + 22, 228, 34, WHITE, ai, "bold")
    for i, name in enumerate(["roc_curve", "calibration"]):
        ai = appear(t, 1.6 + i * 0.5)
        s = img(name)
        sc = 310 / s.get_height()
        x = 80 + i * 410
        rrect(c, x, 266, s.get_width() * sc + 16, 326, 12, (1, 1, 1), ai)
        c.save()
        c.translate(x + 8, 274)
        c.scale(sc, sc)
        c.set_source_surface(s, 0, 0)
        c.paint_with_alpha(ai)
        c.restore()
    a = appear(t, 3.2)
    x = 925
    text(c, "Key finding", x, 300, 20, BLUE, a, "bold")
    lines = [
        "Logistic regression beat",
        "XGBoost in 5-fold CV.",
        "",
        "Engineered ratios already",
        "captured the non-linearity,",
        "and a linear model is easier",
        "to explain in regulated",
        "lending.",
    ]
    for j, ln in enumerate(lines):
        text(c, ln, x, 340 + j * 30, 19, WHITE if j < 2 else MUTED, appear(t, 3.4 + j * 0.08))
    footer(c)


ACTIONS = [
    ("No action", "$0", "5%"),
    ("Auto reminder", "$2", "18%"),
    ("Agent call", "$45", "38%"),
    ("Field visit", "$180", "52%"),
    ("Legal notice", "$650", "61%"),
]
MIX = [
    ("Reminder", 42, BLUE),
    ("Agent call", 23, GREEN),
    ("No action", 19, GRAY),
    ("Field visit", 13, AMBER),
    ("Legal", 3, RED),
]


def s_engine(c, t):
    header(c, t, "DECISION ENGINE", "Every action is a cost-benefit calculation")
    a = appear(t, 0.5)
    rrect(c, 80, 152, 1120, 90, 14, PANEL, a, stroke=BLUE, lw=2)
    text(
        c,
        "Expected value  =  P(default) × balance × recovery rate  −  action cost",
        W / 2,
        208,
        27,
        WHITE,
        a,
        "bold",
        "center",
    )
    ah = appear(t, 1.3)
    text(c, "Action", 100, 290, 15, MUTED, ah, "bold")
    text(c, "Cost", 330, 290, 15, MUTED, ah, "bold")
    text(c, "Recovers", 430, 290, 15, MUTED, ah, "bold")
    for i, (n, cost, rec) in enumerate(ACTIONS):
        ai = appear(t, 1.5 + i * 0.2)
        y = 330 + i * 52
        rrect(c, 80, y - 30, 480, 44, 8, PANEL, ai)
        text(c, n, 100, y, 19, WHITE, ai)
        text(c, cost, 330, y, 19, WHITE, ai, font=MONO)
        text(c, rec, 430, y, 19, GREEN, ai, "bold", font=MONO)
    am = appear(t, 3.0)
    text(c, "Action mix chosen by the model (5,000 loans)", 640, 290, 17, WHITE, am, "bold")
    x0, bw = 640, 560
    grow = appear(t, 3.3, 1.4)
    x = x0
    for _name, pct, col in MIX:
        w = bw * pct / 100 * grow
        c.set_source_rgba(*col, am)
        c.rectangle(x, 315, max(w - 2, 0), 44)
        c.fill()
        x += w
    for i, (n, pct, col) in enumerate(MIX):
        al = appear(t, 4.6 + i * 0.15)
        y = 405 + i * 40
        c.set_source_rgba(*col, al)
        c.rectangle(640, y - 14, 16, 16)
        c.fill()
        text(c, n, 668, y, 18, WHITE, al)
        text(c, f"{pct}%", 860, y, 18, WHITE, al, "bold", font=MONO)
    text(c, "Costly actions only where the numbers justify them", 640, 620, 17, AMBER, appear(t, 5.6), "bold")
    footer(c)


STRATS = [
    ("Perfect foresight (ceiling)", 2.43, (0.35, 0.39, 0.46)),
    ("Model-driven (this project)", 2.01, BLUE),
    ("Call everyone", 1.41, GRAY),
    ("Rule-based on DPD (today)", 1.40, GRAY),
    ("Auto-reminder for everyone", 0.77, GRAY),
]


def s_impact(c, t):
    header(c, t, "BUSINESS IMPACT", "Net value recovered on 5,000 held-out loans")
    scale = 560 / 2.43
    for i, (n, v, col) in enumerate(STRATS):
        ai = appear(t, 0.5 + i * 0.15)
        y = 200 + i * 78
        text(c, n, 80, y + 30, 19, WHITE if "Model" in n else MUTED, ai, "bold" if "Model" in n else "normal")
        g = appear(t, 0.9 + i * 0.2, 1.3)
        rrect(c, 400, y + 4, max(v * scale * g, 12), 40, 6, col, ai)
        text(c, f"${v * g:.2f}M", 400 + v * scale * g + 14, y + 32, 20, WHITE, ai * g, "bold", font=MONO)
    a = appear(t, 3.4, 0.7)
    rrect(c, 80, 600, 1120, 4, 2, LINE, a)
    k = appear(t, 3.6, 0.8)
    text(c, "+43.6%", 80, 660, 46, GREEN, k, "bold")
    text(c, "net recovery vs. rule-based  (+$610K)", 270, 655, 22, WHITE, k)
    text(c, "83%", 800, 660, 46, BLUE, appear(t, 4.2, 0.8), "bold")
    text(c, "of the theoretical max", 910, 655, 22, WHITE, appear(t, 4.2, 0.8))
    text(c, "Synthetic portfolio · a method result, not a real lender's savings", 80, 700, 14, MUTED, appear(t, 5))


STACK = [
    ("Python", BLUE),
    ("scikit-learn Pipelines", BLUE),
    ("XGBoost", BLUE),
    ("pandas · NumPy", BLUE),
    ("Isotonic calibration", GREEN),
    ("Stratified 5-fold CV", GREEN),
    ("ROC · PR-AUC · KS · Brier", GREEN),
    ("Expected-value policy", GREEN),
    ("pytest · 11 tests", AMBER),
    ("ruff linting", AMBER),
    ("GitHub Actions CI", AMBER),
    ("YAML config · CLI", AMBER),
]


def s_stack(c, t):
    header(c, t, "TECH STACK", "Built like production code, not a notebook")
    for i, (n, col) in enumerate(STACK):
        ai = appear(t, 0.5 + i * 0.12)
        x = 80 + (i % 4) * 285
        y = 170 + (i // 4) * 95
        rrect(c, x, y + (1 - ai) * 10, 265, 72, 12, PANEL, ai, stroke=col, lw=2)
        text(c, n, x + 132, y + 44, 18, WHITE, ai, "bold", "center")
    pts = [
        "One sklearn Pipeline from raw columns to prediction: no training/serving skew",
        "Business costs live in config, so the collections team can tune them without code",
        "Tests prove the policy always picks the highest expected-value action",
    ]
    for j, p in enumerate(pts):
        aj = appear(t, 2.4 + j * 0.5)
        y = 500 + j * 46
        c.set_source_rgba(*GREEN, aj)
        c.arc(92, y - 7, 5, 0, 2 * math.pi)
        c.fill()
        text(c, p, 110, y, 20, WHITE, aj)
    footer(c)


def s_outro(c, t):
    a = appear(t, 0.2)
    text(c, "RUN IT YOURSELF", W / 2, 130, 16, BLUE, a, "bold", "center")
    rrect(c, 240, 160, 800, 230, 14, (0.03, 0.05, 0.09), a, stroke=LINE)
    cmds = [
        "git clone https://github.com/imraghava/ml-projects",
        "cd ml-projects/03-smart-loan-recovery",
        'pip install -e ".[dev]"',
        "loan-recovery train   # ~5 s, writes reports/",
    ]
    for i, cm in enumerate(cmds):
        ai = appear(t, 0.5 + i * 0.3)
        text(c, "$", 272, 214 + i * 44, 18, GREEN, ai, "bold", font=MONO)
        text(c, cm, 296, 214 + i * 44, 18, WHITE, ai, font=MONO)
    a2 = appear(t, 2.0, 0.8)
    text(c, "Raghava Mahankali", W / 2, 470, 34, WHITE, a2, "bold", "center")
    text(c, "AI Engineer  ·  Lead Full Stack .NET Developer", W / 2, 510, 20, MUTED, a2, align="center")
    text(c, "github.com/imraghava/ml-projects", W / 2, 570, 22, BLUE, appear(t, 2.6, 0.8), "bold", "center")


SCENES = [
    ("01_title", s_title, 5.0),
    ("02_problem", s_problem, 7.5),
    ("03_approach", s_approach, 8.0),
    ("04_terminal", s_terminal, 12.0),
    ("05_models", s_models, 8.5),
    ("06_engine", s_engine, 8.5),
    ("07_impact", s_impact, 8.0),
    ("08_stack", s_stack, 7.0),
    ("09_outro", s_outro, 6.0),
]
FADE = 0.35


def frame(fn, t, dur):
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


def render_scene(name, fn, dur):
    tmp, final = f"{OUT}/{name}.tmp.mp4", f"{OUT}/{name}.mp4"
    p = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgra",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-crf",
            "20",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            tmp,
        ],
        stdin=subprocess.PIPE,
    )
    for i in range(int(round(dur * FPS))):
        surf = frame(fn, i / FPS, dur)
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, final)


if __name__ == "__main__":
    if sys.argv[1:] and sys.argv[1] == "stills":
        for name, fn, dur in SCENES:
            frame(fn, dur - 0.6, dur).write_to_png(os.path.join(HERE, f"still_{name}.png"))
    else:
        for name, fn, dur in SCENES:
            render_scene(name, fn, dur)
            print("rendered", name, flush=True)
