"""Render demo.mp4 / demo.gif for project 15 from the reports and the recorded frames."""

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
GRAYISH = GRAY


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


CP = {c["day"]: c for c in RES["checkpoints"]}
D21 = CP[21]["test"]
CE = RES["commitment_effect"]
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 15  ·  KOTLIN + LOGISTIC REGRESSION", "Resolution Keeper",
                             ["A New Year habit tracker that predicts",
                              "which habits will stick, and why."]), 5),
    ("02_idea", bullets_scene("THE IDEA", "Today-you vs future-you", [
        ("Future-you gets the benefit of the habit; today-you pays the effort", AMBER),
        ("Today-you only counts part of that benefit: present bias", AMBER),
        ("Each repetition makes it easier; a commitment changes today's payoff", BLUE),
        ("A model reads your streaks and predicts if it lasts to week 10", GREEN),
    ], "Written in Kotlin, compiled to JavaScript, installable on your phone."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From check-ins to a prediction", [
        ("Simulator", "people with present\nbias and habits", AMBER),
        ("Check-ins", "70 days each,\n8,000 people", WHITE),
        ("Features", "streaks, misses,\ntrend, commitment", WHITE),
        ("Logistic reg.", "Newton's method,\nfrom scratch", WHITE),
        ("Held-out test", "4,000 new people\n+ a harder world", GREEN),
        ("Kotlin/JS", "same code runs\nin the browser", BLUE),
    ]), 8),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_learning", bars_scene("THE ML PART", "The longer you track, the better it knows",
                               "AUC on 4,000 held-out simulated people (0.5 = coin flip, 1 = perfect): model vs counting days done",
                               [row for d in (7, 14, 21, 28) for row in (
                                   (f"day {d}: model", CP[d]["test"]["model"]["auc"], GREEN if d == 21 else BLUE),
                                   (f"day {d}: days done", CP[d]["test"]["rate_rule"]["auc"], GRAYISH))],
                               lambda v: f"{v:.3f}", 1.0), 9),
    ("06_results", stats_scene("RESULTS", "Day 21, held-out test", [
        (f"{D21['model']['auc']:.3f}", f"AUC, vs {D21['rate_rule']['auc']:.3f}\nfor counting days", GREEN),
        (f"{D21['model']['accuracy'] * 100:.1f}%", f"right, vs {D21['majority']['accuracy'] * 100:.0f}% for\nalways \"won't stick\"", AMBER),
        (f"{CP[21]['shift']['model']['auc']:.3f}", "AUC in a harder\nworld it never saw", BLUE),
        ("11", "automated tests\n(kotlin.test)", SKY),
    ], "Honest: all people are simulated, and the simple baseline is already strong."), 8),
    ("07_game", stats_scene("THE GAME, INSIDE THE SIMULATOR", "What a commitment device does", [
        (f"{CE['stuck_no_one_committed'] * 100:.1f}%", "stick with no\ncommitment", RED),
        (f"{CE['stuck_everyone_committed'] * 100:.1f}%", "same people, same days,\nwith a stake", GREEN),
    ], "The logic of the game, not a measured effect on real people."), 6),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("Kotlin 2.3", BLUE), ("Kotlin/JS", BLUE), ("Logistic regression", AMBER), ("Newton's method", AMBER),
        ("Simulation", AMBER), ("kotlin.test", SKY), ("PWA (offline)", GREEN), ("Capacitor APK", GREEN),
        ("GitHub Actions", GREEN), ("Hugging Face", GREEN),
    ], ["No server: the Kotlin model runs in your browser",
        "Re-train it from scratch in the browser in a fraction of a second"]), 7),
    ("09_outro", outro_scene(
        ["cd 15-resolution-keeper", "scripts/build.sh", "python3 -m http.server -d dist 8015"],
        [("Live: huggingface.co/spaces/imraghava/resolution-keeper", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Resolution Keeper")
