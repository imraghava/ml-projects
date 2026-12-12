"""Render demo.mp4 / demo.gif for project 05. Run after `keyboard run` and demo/capture_frames.py."""

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GRAY, GREEN, SKY, WHITE, bars_scene, bullets_scene, chips_scene, flow_scene, frames_scene, main,
    outro_scene, stats_scene, terminal_scene, title_scene,
)

M = json.load(open(os.path.join(HERE, "..", "reports", "metrics.json")))
KB = M["keyboard"]
TRI, BI, UNI = (KB["Trigram Kneser-Ney (2 words)"], KB["Bigram (previous word)"], KB["Most frequent words"])
FRAMES = sorted(glob.glob(os.path.join(HERE, "frames", "*.png")))
P = M["perplexity"]

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 05  ·  NLP", "Predictive Keyboard",
                             ["A Kneser-Ney language model, written from scratch,",
                              "that finishes your sentences about APIs."]), 5),
    ("02_problem", bullets_scene("THE PROBLEM", "Generic keyboards don't speak 'developer'", [
        ("Words like parameter, decorator, pydantic are rare in everyday text", AMBER),
        ("A good suggestion depends on the previous words, not just the letters", BLUE),
        ("It must respond instantly, on every keystroke", BLUE),
        ("And be judged on text it has never seen", AMBER),
    ], "So: a from-scratch n-gram model, tested on held-out documents."), 7),
    ("03_typing", frames_scene("LIVE IN THE BROWSER", "15 words, 21 key presses",
                               FRAMES, 0.42, "Real recording: suggestions update with every letter, 1/2/3 to accept",
                               430), 0.6 + 0.42 * len(FRAMES) + 1.8),
    ("04_flow", flow_scene("HOW IT WORKS", "From documentation to suggestions", [
        ("Corpus", "139K words of FastAPI, Pydantic,\nTyper docs, split by document", WHITE),
        ("Kneser-Ney", "interpolated trigram,\ncontinuation counts", WHITE),
        ("Top-k tables", "best 8 words per context,\nranked by full probability", WHITE),
        ("Backoff", "2 words → 1 word → common\n→ complete the prefix", WHITE),
        ("JS engine", "0.8 MB, ~2 µs per\nsuggestion, in the browser", AMBER),
        ("Parity test", "identical to Python on\n5,000+ cases", GREEN),
    ]), 7),
    ("05_cli", terminal_scene("COMMAND LINE", "Same model, from Python", [
        (0.5, "cmd", 'keyboard suggest "you can "'),
        (1.4, "ok", "['use', 'also', 'declare']"),
        (2.0, "cmd", 'keyboard suggest "path operation "'),
        (2.9, "ok", "['function', 'decorator', 'functions']"),
        (3.5, "cmd", 'keyboard suggest "the path op"'),
        (4.4, "ok", "['operation', 'operations', 'openapi']"),
        (5.0, "cmd", "keyboard run"),
        (5.9, "out", f"perplexity  1-gram {P['1-gram']}   2-gram {P['2-gram']}   3-gram {P['3-gram']}   "
                     f"4-gram {P['4-gram']}"),
        (6.4, "ok", f"keystrokes saved {TRI['keystroke_savings_pct']}%   top-3 next word {TRI['top3_next_word_pct']}%"),
    ], "Evaluated on 52 documents the model never saw"), 8),
    ("06_ksr", bars_scene("RESULTS", "Right word in the top 3, before typing a letter",
                          "Held-out documents · 30,548 words", [
                              ("Most frequent words", UNI["top3_next_word_pct"], GRAY),
                              ("Bigram (previous word)", BI["top3_next_word_pct"], SKY),
                              ("Trigram Kneser-Ney", TRI["top3_next_word_pct"], GREEN),
                          ], lambda v: f"{v:.1f}%", 40,
                          (f"{TRI['keystroke_savings_pct']}%", "of keystrokes saved overall",
                           "(word completion alone: 45.1%; context adds the rest)")), 7),
    ("07_stats", stats_scene("HEADLINE", "Small, fast, accurate", [
        (f"{TRI['keystroke_savings_pct']}%", "keystrokes saved on\nunseen documents", GREEN),
        (f"{P['3-gram']:.0f}", "trigram perplexity\n(unigram 422)", BLUE),
        ("0.8 MB", "lookup tables shipped\nto the browser", AMBER),
        ("100%", "same suggestions as\nPython (parity test)", GREEN),
    ], "No NLP libraries: the Kneser-Ney maths is implemented and unit-tested from scratch."), 6),
    ("08_stack", chips_scene("TECH", "How it's built", [
        ("Python", BLUE), ("Kneser-Ney from scratch", BLUE), ("Perplexity eval", BLUE), ("Typing simulation", BLUE),
        ("JavaScript engine", GREEN), ("Node parity test", GREEN), ("Playwright UI test", GREEN),
        ("Hugging Face Space", GREEN), ("pytest · 8 tests", AMBER), ("GitHub Actions deploy", AMBER),
        ("Doc-level split", AMBER), ("MIT-licensed corpus", AMBER),
    ], ["Probabilities provably sum to 1 for every context (tested)",
        "Honest attribution: completion vs. context, measured separately",
        "Live demo is a free static Space, deployed by CI"]), 7),
    ("09_outro", outro_scene([
        "cd ml-projects/05-predictive-keyboard && pip install -e .",
        'keyboard suggest "you can "',
        "keyboard export-web && python -m http.server -d web 8000",
    ], [("huggingface.co/spaces/imraghava/predictive-keyboard", AMBER),
        ("github.com/imraghava/ml-projects/tree/main/05-predictive-keyboard", BLUE)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Predictive Keyboard")
