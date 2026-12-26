"""Render demo.mp4 / demo.gif for project 19 from the reports and the recorded frames (run capture_frames.py first)."""

import json
import os
import sys
import textwrap

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GRAY, GREEN, PANEL, RED, SKY, WHITE, appear, bars_scene, bullets_scene, chips_scene,
    flow_scene, footer, image, main, outro_scene, rrect, stats_scene, text, title_scene,
)

RES = json.load(open(os.path.join(HERE, "..", "reports", "results.json")))
FRAMES = os.path.join(HERE, "frames")
STEPS = json.load(open(os.path.join(FRAMES, "steps.json")))
SMALL = os.path.join(HERE, "composed")
SHOT_W, SHOT_H = 880, 550


def shot(frame: int) -> str:
    out = os.path.join(SMALL, f"{frame:03d}.png")
    if not os.path.exists(out):
        os.makedirs(SMALL, exist_ok=True)
        Image.open(os.path.join(FRAMES, f"{frame:03d}.jpg")).convert("RGB").resize((SHOT_W, SHOT_H), Image.LANCZOS).save(out)
    return out


TICK, HOLD = 0.45, 2
SEQ = [s for s in STEPS for _ in range(1 if s["hold"] == 1 else s["hold"] * HOLD)]


def app_scene(c, t):
    a = appear(t, 0.1)
    text(c, "LIVE DEMO  ·  THE REAL APP, IN A BROWSER", 50, 50, 15, BLUE, a, "bold")
    step = SEQ[min(int(max(0.0, t - 0.4) / TICK), len(SEQ) - 1)]
    image(c, shot(step["frame"]), 40, 90, h=SHOT_H, alpha=appear(t, 0.2, 0.4))
    rrect(c, 945, 250, 300, 230, 16, PANEL, a)
    lines = textwrap.wrap(step["caption"], 19)
    y0 = 365 - (len(lines) - 1) * 16
    for i, line in enumerate(lines):
        text(c, line, 1095, y0 + i * 32, 22, WHITE, a, "bold", "center")
    footer(c)


TM, W100, W25, C, CH = RES["test"]["mean"], RES["who_wrote"]["100"], RES["who_wrote"]["25"], RES["copying"], RES["selection"]["chosen"]
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 19  ·  RUBY + RUBY.WASM + A LANGUAGE MODEL", "Story Spinner",
                             ["Stories in the style of five classic authors,",
                              "written word by word. Ruby, in your browser."]), 5),
    ("02_idea", bullets_scene("THE IDEA", "A Markov chain that writes stories", [
        ("Count which words follow every run of 3 words in the books", BLUE),
        ("Roll a weighted die for the next word, again and again", BLUE),
        ("Kneser-Ney smoothing: unseen word runs still get a fair chance", AMBER),
        ("One model per author, so it can also guess who wrote a passage", GREEN),
    ], "Written from scratch in Ruby, running in your browser with ruby.wasm."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From ten public-domain books to a story", [
        ("10 books", "Gutenberg, five\nstyles", WHITE),
        ("Tokens", "words, punctuation,\nparagraphs", WHITE),
        ("Counts", f"{CH['order']}-grams, pruned\nto {CH['mb']} MB", AMBER),
        ("Kneser-Ney", "modified, three\ndiscounts", GREEN),
        ("Sampling", "temperature,\nblends", WHITE),
        ("ruby.wasm", "Ruby in a\nWeb Worker", BLUE),
    ]), 8),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_bars", bars_scene("HELD-OUT TEST", "How surprised is each model by text it never saw?",
                           "Mean perplexity over the five styles: words it is effectively choosing between (lower is better)",
                           [("Textbook bigram (add-one)", TM["bigram_add_one"], RED),
                            ("Word frequency only", TM["unigram"], GRAY),
                            ("Kneser-Ney 4-gram", TM["model"], GREEN)],
                           lambda v: f"{v:,.0f}", TM["bigram_add_one"] * 1.1), 8),
    ("06_bars2", bars_scene("WHO WROTE THIS?", f"Naming the author of {W100['passages']:,} held-out passages",
                            "100-token passages, mean accuracy over the five styles (higher is better)",
                            [("Guessing", W100["chance"], GRAY),
                             ("Word counts only", W100["unigram"], AMBER),
                             ("Kneser-Ney models", W100["model"], GREEN)],
                            lambda v: f"{v:.1f}%", 100), 8),
    ("07_results", stats_scene("RESULTS", "Measured honestly", [
        (f"{TM['model']:.0f}", f"test perplexity\n(word frequency {TM['unigram']:.0f})", GREEN),
        (f"{W25['model']:.1f}%", f"author right on 25 tokens\n(word counts {W25['unigram']:.1f}%)", BLUE),
        (f"{C['mean_generated']:.1f}%", f"8-word runs copied\n(real text {C['mean_test_text']:.1f}%)", AMBER),
        ("16", "automated tests\n(Ruby + ruby.wasm)", SKY),
    ], "Honest: three words of memory means no plot, and it lifts a few stock phrases."), 8),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("Ruby 3.4", RED), ("ruby.wasm", RED), ("Web Worker", BLUE), ("n-gram LM", AMBER),
        ("Kneser-Ney", AMBER), ("Perplexity", GREEN), ("Bayes' rule", GREEN), ("PWA (offline)", GREEN),
        ("Capacitor APK", SKY), ("GitHub Actions", SKY), ("Hugging Face", SKY),
    ], ["No server: Ruby itself runs in your browser, offline after one visit",
        "CI re-trains from the books and checks the numbers match"]), 7),
    ("09_outro", outro_scene(
        ["cd 19-story-spinner", "npm ci && scripts/test.sh --train", "python3 scripts/build_site.py"],
        [("Live: huggingface.co/spaces/imraghava/story-spinner", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Story Spinner")
