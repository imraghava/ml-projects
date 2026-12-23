"""Render demo.mp4 / demo.gif for project 16 from the results and the recorded frames (run capture_frames.py first)."""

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


TICK, HOLD = 0.52, 2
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


T = {r["method"]: r for r in RES["test"]}
ROWS = RES["test"]
FINAL, EACH, KEYS, POS = ROWS[-1], ROWS[-2], ROWS[2], ROWS[1]
D = RES["data"]
SHORT = ["Always \"Action\"", "Position only", "Keyword rules", "Model, alone", "Model + order"]

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 16  ·  C# + BLAZOR WEBASSEMBLY", "Interview Answer Coach",
                             ["Paste a \"tell me about a time\" answer.",
                              "Get a STAR score and tips, in your browser."]), 5),
    ("02_idea", bullets_scene("THE IDEA", "Interviewers listen for STAR", [
        ("Situation: where you were and what was going wrong", BLUE),
        ("Task: what YOU were responsible for", (0.69, 0.49, 0.95)),
        ("Action: what you actually did, step by step", GREEN),
        ("Result: what changed, ideally with a number", AMBER),
    ], "A C# model labels every sentence, then a checklist scores the shape."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From an answer to a score", [
        ("Your answer", "split into\nsentences", WHITE),
        ("Features", "words, openers,\nposition, numbers", WHITE),
        ("Softmax reg.", "AdaGrad + L2,\nfrom scratch", AMBER),
        ("Viterbi", "STAR parts\ncome in order", AMBER),
        ("Checklist", "score out of 100\n+ tips", GREEN),
        ("Blazor WASM", "the same C#\nin your browser", BLUE),
    ]), 8),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_results", bars_scene("THE ML PART", "Sentences labelled correctly",
                              f"{D['test_answers']} hand-written answers ({D['test_sentences']} sentences) it never saw; trained only on synthetic answers",
                              [(SHORT[i], r["accuracy"], GREEN if i == 4 else (BLUE if i == 3 else GRAY)) for i, r in enumerate(ROWS)],
                              lambda v: f"{v * 100:.1f}%", 1.0), 9),
    ("06_stats", stats_scene("RESULTS", "Held-out test", [
        (f"{FINAL['accuracy'] * 100:.1f}%", f"sentences right, vs\n{KEYS['accuracy'] * 100:.1f}% for keyword rules", GREEN),
        (f"{FINAL['macro_f1_star'] + 1e-6:.3f}", "macro-F1 over\nS, T, A, R", AMBER),
        (f"{FINAL['missing_parts_caught']} of {FINAL['missing_parts_total']}", "missing STAR parts\ncaught", BLUE),
        ("11", "automated tests\n(offline C# runner)", SKY),
    ], f"Honest: {RES['synthetic_test_accuracy'] * 100:.0f}% on synthetic answers, so the templates are far easier than real writing."), 8),
    ("07_tech", chips_scene("TECH", "Built with", [
        ("C# 12", BLUE), (".NET 8", BLUE), ("Blazor WebAssembly", BLUE), ("Softmax regression", AMBER),
        ("Viterbi decoding", AMBER), ("Synthetic data", AMBER), ("PWA (offline)", GREEN), ("Capacitor APK", GREEN),
        ("Playwright", SKY), ("GitHub Actions", GREEN), ("Hugging Face", GREEN),
    ], ["No server: your answer never leaves your device",
        "CI re-trains the model and checks the results match exactly"]), 7),
    ("08_outro", outro_scene(
        ["cd 16-interview-coach", "scripts/test.sh", "dotnet run --project src/Coach.Web"],
        [("Live: huggingface.co/spaces/imraghava/interview-coach", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Interview Answer Coach")
