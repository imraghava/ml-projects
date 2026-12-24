"""Render demo.mp4 / demo.gif for project 17 from the reports and the recorded frames (run capture_frames.py first)."""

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


ALL, NEW = RES["test_all_gifts"], RES["test_new_gifts"]
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 17  ·  DART + FLUTTER WEB + RECOMMENDER", "Gift Finder",
                             ["Five quick questions, six gift ideas,",
                              "and the reasons behind each one."]), 5),
    ("02_idea", bullets_scene("THE IDEA", "Better than a \"top 50 gifts\" list", [
        ("Gift lists sort by popularity: the same candle for everyone", AMBER),
        ("A content-based recommender compares the person with what each gift is", BLUE),
        ("The hard part: how much each match should count", BLUE),
        ("So a model learns the weights from examples", GREEN),
    ], "Written in Dart, running in your browser with Flutter, installable on your phone."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From five answers to six gifts", [
        ("Five answers", "who, loves, vibe,\nstyle, budget", WHITE),
        ("150 gifts", "hand-tagged,\n30 held out", AMBER),
        ("345 features", "each answer x\nthe gift's tags", WHITE),
        ("Logistic reg.", "AdaGrad + L2,\nfrom scratch", WHITE),
        ("+ popularity", "a little,\nchosen on dev", WHITE),
        ("Flutter Web", "same Dart code\nin the browser", BLUE),
    ]), 8),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_bars", bars_scene("THE ML PART", "Precision@5 on 2,000 held-out simulated people",
                           "Share of the top 5 gifts that are in the person's true top 10 of 150",
                           [("Random", ALL["random"]["precision_at_5"], GRAY),
                            ("Most loved overall", ALL["popularity"]["precision_at_5"], GRAY),
                            ("Hand-written tag rules", ALL["tag_rules"]["precision_at_5"], AMBER),
                            ("Learned model", ALL["model"]["precision_at_5"], BLUE),
                            ("Learned + popularity", ALL["hybrid"]["precision_at_5"], GREEN)],
                           lambda v: f"{v * 100:.1f}%", 1.0), 8),
    ("06_results", stats_scene("RESULTS", "Held-out test", [
        (f"{ALL['hybrid']['top_pick_is_favourite'] * 100:.1f}%", f"top pick a favourite\n(rules: {ALL['tag_rules']['top_pick_is_favourite'] * 100:.1f}%)", GREEN),
        (f"{NEW['model']['precision_at_5'] * 100:.1f}%", f"precision@5, new gifts\n(rules: {NEW['tag_rules']['precision_at_5'] * 100:.1f}%)", BLUE),
        ("0.0%", "gifts that don't suit\nthe person, in the top 5", AMBER),
        ("14", "automated tests\n(Dart + Flutter)", SKY),
    ], "Honest: the people are simulated, and I wrote the gift tags."), 8),
    ("07_tech", chips_scene("TECH", "Built with", [
        ("Dart 3", BLUE), ("Flutter Web", BLUE), ("CanvasKit", BLUE), ("Logistic regression", AMBER),
        ("Feature crosses", AMBER), ("NDCG / precision@k", AMBER), ("PWA (offline)", GREEN),
        ("Capacitor APK", GREEN), ("GitHub Actions", GREEN), ("Hugging Face", GREEN),
    ], ["No server: the Dart model runs in your browser",
        "Re-trains from scratch in about 10 seconds, and CI checks the numbers match"]), 7),
    ("08_outro", outro_scene(
        ["cd 17-gift-finder", "scripts/test.sh --train", "cd app && flutter run -d chrome"],
        [("Live: huggingface.co/spaces/imraghava/gift-finder", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Gift Finder")
