"""Render the project demo video (demo.mp4), one clip per scene.

Usage (from this folder, after `rag-agent eval` and with screenshots in ../docs):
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
ROOT = os.path.join(HERE, "..")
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
    text(c, "Enterprise RAG Agent", 80, 690, 13, MUTED, 0.8)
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
_imgs = {}


def img(rel):
    if rel not in _imgs:
        _imgs[rel] = cairo.ImageSurface.create_from_png(os.path.join(ROOT, rel))
    return _imgs[rel]


def s_title(c, t):
    a = appear(t, 0.2, 0.8)
    text(c, "PORTFOLIO PROJECT  ·  GENERATIVE AI", W / 2, 245, 16, BLUE, a, "bold", "center")
    a1 = appear(t, 0.5, 0.8)
    text(c, "Enterprise RAG Agent", W / 2, 325, 62, WHITE, a1, "bold", "center", dy=(1 - a1) * 16)
    a2 = appear(t, 1.2, 0.8)
    text(c, "Cited answers from company documentation,", W / 2, 390, 24, MUTED, a2, align="center")
    text(c, "and an honest “I don't know” when the docs don't cover it.", W / 2, 424, 24, MUTED, a2, align="center")
    a3 = appear(t, 2.0, 0.8)
    c.set_source_rgba(*BLUE, a3)
    c.rectangle(W / 2 - 40, 468, 80, 3)
    c.fill()
    text(c, "Raghava Mahankali  ·  AI Engineer", W / 2, 518, 20, WHITE, a3, align="center")


def s_problem(c, t):
    header(c, t, "THE PROBLEM", "A generic chatbot confidently makes things up")
    pts = [
        ("Knowledge lives in thousands of pages of internal docs", AMBER),
        ("Engineers lose hours searching for the right section", AMBER),
        ("LLMs answer fluently even when they don't know", RED),
        ("People act on those answers, so a wrong one is costly", RED),
    ]
    for i, (p, col) in enumerate(pts):
        ai = appear(t, 0.7 + i * 0.6)
        y = 230 + i * 86
        rrect(c, 80, y - 42, 1120, 66, 12, PANEL, ai)
        c.set_source_rgba(*col, ai)
        c.arc(116, y - 9, 8, 0, 2 * math.pi)
        c.fill()
        text(c, p, 144, y, 25, WHITE, ai, dy=(1 - ai) * 8)
    a = appear(t, 3.4)
    text(c, "Goal: find the right page, show the source, refuse when unsure.", 80, 610, 23, GREEN, a, "bold")
    footer(c)


def s_arch(c, t):
    header(c, t, "ARCHITECTURE", "From raw docs to a cited answer")
    boxes = [
        ("Markdown docs", "123 pages, code examples\ninlined", WHITE),
        ("Smart chunking", "1,125 chunks, heading path\n+ deep link each", WHITE),
        ("Hybrid search", "BM25 + FAISS vectors\nfused with RRF", WHITE),
        ("Guardrail", "query coverage ≥ 0.48\nelse refuse, no LLM call", AMBER),
        ("Agent", "LLM + search_docs tool\nfor follow-up searches", WHITE),
        ("Cited answer", "invalid citations dropped,\nungrounded answers flagged", GREEN),
    ]
    bw, bh = 330, 150
    xs, ys = [80, 475, 870], [190, 430]
    for i, (title, sub, col) in enumerate(boxes):
        ai = appear(t, 0.6 + i * 0.7)
        x, y = xs[i % 3], ys[i // 3]
        rrect(c, x, y + (1 - ai) * 12, bw, bh, 14, PANEL, ai, stroke=col if col != WHITE else LINE, lw=2)
        text(c, f"{i + 1:02d}", x + 24, y + 42, 15, BLUE, ai, "bold", font=MONO)
        text(c, title, x + 64, y + 42, 21, col, ai, "bold")
        for j, line in enumerate(sub.split("\n")):
            text(c, line, x + 24, y + 86 + j * 28, 18, MUTED, ai)
        if i < 5:
            na = appear(t, 0.6 + (i + 1) * 0.7)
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


def screenshot_scene(c, t, rel, kicker, title, caption, cap_col):
    header(c, t, kicker, title)
    s = img(rel)
    a = appear(t, 0.4, 0.6)
    zoom = 1.0 + 0.04 * min(t / 6.0, 1.0)
    sc = 455 / s.get_height() * zoom
    w = s.get_width() * sc
    x0, y0 = (W - w) / 2, 150
    rrect(c, x0 - 6, y0 - 6, w + 12, s.get_height() * sc + 12, 12, (1, 1, 1), a)
    c.save()
    c.rectangle(x0, y0, w, s.get_height() * sc)
    c.clip()
    c.translate(x0, y0)
    c.scale(sc, sc)
    c.set_source_surface(s, 0, 0)
    c.paint_with_alpha(a)
    c.restore()
    ac = appear(t, 1.6)
    rrect(c, 80, 640, 1120, 44, 10, PANEL, ac)
    text(c, caption, W / 2, 669, 19, cap_col, ac, "bold", "center")


def s_answer(c, t):
    screenshot_scene(
        c,
        t,
        "docs/screenshot-answer.png",
        "LIVE APP",
        "Every claim links to its exact source",
        "Answers in milliseconds  ·  citations [1] [2] open the exact documentation section",
        GREEN,
    )


def s_refusal(c, t):
    screenshot_scene(
        c,
        t,
        "docs/screenshot-refusal.png",
        "GUARDRAIL",
        "Out-of-scope? It says so.",
        "“Django ORM migrations” isn't in these docs: refused before any LLM call",
        AMBER,
    )


RET = [
    ("BM25 (keyword)", 0.945, 0.763, GRAY),
    ("Dense (vector)", 0.945, 0.796, (0.58, 0.77, 0.99)),
    ("Hybrid (RRF)", 0.964, 0.771, BLUE),
]


def s_retrieval(c, t):
    header(c, t, "EVALUATION · RETRIEVAL", "55 real questions, each labelled with its answer page")
    text(c, "Right page in the top 5 (Hit@5)", 80, 200, 19, MUTED, appear(t, 0.4), "bold")
    for i, (n, h5, _mrr, col) in enumerate(RET):
        ai = appear(t, 0.6 + i * 0.2)
        y = 232 + i * 74
        text(c, n, 80, y + 34, 21, WHITE if "Hybrid" in n else MUTED, ai, "bold" if "Hybrid" in n else "normal")
        g = appear(t, 0.9 + i * 0.2, 1.2)
        rrect(c, 320, y + 8, max(720 * h5 * g, 10), 40, 6, col, ai)
        text(c, f"{100 * h5 * g:.1f}%", 320 + 720 * h5 * g + 14, y + 37, 21, WHITE, ai * g, "bold", font=MONO)
    k = appear(t, 3.0, 0.7)
    rrect(c, 80, 480, 1120, 150, 14, PANEL, k)
    text(c, "96.4%", 112, 565, 54, GREEN, k, "bold")
    text(c, "of questions: the answering page is in the top 5", 330, 548, 22, WHITE, k)
    text(c, "~5 ms per search  ·  1,125 chunks  ·  tuned and tested in CI", 330, 584, 19, MUTED, k)
    footer(c)


def s_guard(c, t):
    header(c, t, "EVALUATION · GUARDRAIL", "Refuse what the docs can't answer")
    a = appear(t, 0.4)
    text(
        c,
        "Signal: query coverage, the share of the question's informative words found in the top results.",
        80,
        190,
        19,
        MUTED,
        a,
    )
    text(
        c,
        "Threshold tuned with stratified 5-fold cross-validation: rates below are on unseen questions.",
        80,
        220,
        19,
        MUTED,
        a,
    )
    cards = [
        ("94.5%", "answerable questions\nlet through", GREEN),
        ("90%", "off-topic questions\nrefused", AMBER),
        ("100%", "near-miss tech questions\n(Django, Spring, EF Core)\nrefused", AMBER),
    ]
    for i, (v, lab, col) in enumerate(cards):
        ai = appear(t, 1.0 + i * 0.5)
        x = 80 + i * 380
        rrect(c, x, 268, 360, 260, 16, PANEL, ai, stroke=col, lw=2)
        text(c, v, x + 180, 372, 64, col, ai, "bold", "center")
        for j, ln in enumerate(lab.split("\n")):
            text(c, ln, x + 180, 430 + j * 30, 21, WHITE, ai, align="center")
    text(
        c,
        "Cheaper and safer: no LLM call is spent on questions the docs can't answer.",
        80,
        600,
        21,
        WHITE,
        appear(t, 3.0),
        "bold",
    )
    footer(c)


STACK = [
    ("Python", BLUE),
    ("BM25 on sparse matrices", BLUE),
    ("FAISS vector index", BLUE),
    ("Reciprocal Rank Fusion", BLUE),
    ("Azure OpenAI · OpenAI · HF", GREEN),
    ("Tool-calling agent", GREEN),
    ("Citation validation", GREEN),
    ("CV-tuned guardrail", GREEN),
    ("FastAPI REST API", AMBER),
    ("Gradio web app", AMBER),
    ("28 tests + quality gate", AMBER),
    ("CI/CD → Hugging Face", AMBER),
]


def s_stack(c, t):
    header(c, t, "ENGINEERING", "Built like a product, not a notebook")
    for i, (n, col) in enumerate(STACK):
        ai = appear(t, 0.5 + i * 0.12)
        x, y = 80 + (i % 4) * 285, 170 + (i // 4) * 95
        rrect(c, x, y + (1 - ai) * 10, 265, 72, 12, PANEL, ai, stroke=col, lw=2)
        text(c, n, x + 132, y + 44, 17, WHITE, ai, "bold", "center")
    pts = [
        "Works with no API key: falls back to cited extractive answers, so the demo never breaks",
        "Swap in any Markdown docs with one command: rag-agent ingest ./docs",
        "CI fails the build if retrieval quality or the guardrail regress",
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
    text(c, "TRY IT", W / 2, 130, 16, BLUE, a, "bold", "center")
    rrect(c, 240, 160, 800, 230, 14, (0.03, 0.05, 0.09), a, stroke=LINE)
    cmds = [
        "cd ml-projects/11-enterprise-rag-agent",
        'pip install -e ".[dev,ui,neural]"',
        'rag-agent ask "How do I return a 404?"',
        "python app.py        # web app",
    ]
    for i, cm in enumerate(cmds):
        ai = appear(t, 0.5 + i * 0.3)
        text(c, "$", 272, 214 + i * 44, 18, GREEN, ai, "bold", font=MONO)
        text(c, cm, 296, 214 + i * 44, 18, WHITE, ai, font=MONO)
    a2 = appear(t, 2.0, 0.8)
    text(c, "Raghava Mahankali", W / 2, 465, 34, WHITE, a2, "bold", "center")
    text(c, "AI Engineer  ·  Lead Full Stack .NET Developer", W / 2, 503, 20, MUTED, a2, align="center")
    a3 = appear(t, 2.6, 0.8)
    text(c, "huggingface.co/spaces/imraghava/enterprise-rag-agent", W / 2, 560, 21, AMBER, a3, "bold", "center")
    text(c, "github.com/imraghava/ml-projects", W / 2, 598, 21, BLUE, a3, "bold", "center")


SCENES = [
    ("01_title", s_title, 5.0),
    ("02_problem", s_problem, 6.5),
    ("03_arch", s_arch, 8.0),
    ("04_answer", s_answer, 7.0),
    ("05_refusal", s_refusal, 6.0),
    ("06_retrieval", s_retrieval, 7.5),
    ("07_guard", s_guard, 7.5),
    ("08_stack", s_stack, 7.0),
    ("09_outro", s_outro, 6.5),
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
