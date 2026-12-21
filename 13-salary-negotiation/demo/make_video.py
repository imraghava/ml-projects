"""Render demo.mp4 / demo.gif for project 13 from reports/results.json and the recorded frames."""

import json
import os
import sys
import textwrap

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GREEN, PANEL, RED, SKY, WHITE, appear, bars_scene, bullets_scene, chips_scene,
    flow_scene, footer, image, main, outro_scene, rrect, stats_scene, text, title_scene,
)

R = json.load(open(os.path.join(HERE, "..", "reports", "results.json")))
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


S = {r["strategy"]: r for r in R["strategies"]}
CO = R["coach"]
ORDER = ["coach", "ten_percent", "accept_first", "split", "anchor_high"]
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 13  ·  PYTHON + BAYESIAN AI", "Salary Negotiation Simulator",
                             ["Practise asking for a raise against an AI boss",
                              "with a hidden limit, and a coach that reads it."]), 5),
    ("02_idea", bullets_scene("THE IDEA", "How much should you ask for?", [
        ("Ask too little: you leave money on the table", AMBER),
        ("Ask too much: they may walk away", RED),
        ("Their limit is hidden, but every offer and every word leaks clues", BLUE),
        ("Bayes' rule turns those clues into odds: game theory #16", GREEN),
    ], "Practise against an AI boss, with a Bayesian coach at your side."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "Pure Python, running in your browser", [
        ("AI boss", "hidden limit, opens low,\nconcedes, may walk", WHITE),
        ("Your move", "ask, hold or accept,\n5 rounds + final offer", WHITE),
        ("Bayes' rule", "2,415 possible bosses,\nupdated every move", AMBER),
        ("Coach's tip", "the ask with the best\naverage outcome", GREEN),
        ("Strategy lab", "5 styles vs the\nsame bosses", WHITE),
        ("Pyodide", "Python in WebAssembly,\ninstallable, offline", BLUE),
    ]), 8),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_strategies", bars_scene("RESULTS", "Which negotiating style earns the most?",
                                 "Share of the boss's hidden limit you end up with · the same 1,000 AI bosses for every style",
                                 [(S[k]["label"], 100 * S[k]["share_of_limit"], GREEN if k == "coach" else BLUE if k == "ten_percent" else AMBER)
                                  for k in ORDER],
                                 lambda v: f"{v:.1f}%", 100,
                                 callout=(f"+${S['coach']['avg_gain_vs_first_offer']:,}",
                                          "average gain over the first offer with the coach,",
                                          f"vs +${S['ten_percent']['avg_gain_vs_first_offer']:,} for \"ask for 10% more\"")), 8),
    ("06_coach", stats_scene("THE COACH", "How well does it read the boss?", [
        (f"{CO['rounds'][0]['mean_abs_error_pct']:.1f}%", "error from the first\noffer alone", GREEN),
        (f"{CO['rule_of_thumb_error_pct']:.1f}%", "error of the rule\n\"budget = offer + 10%\"", AMBER),
        (f"{100 * S['coach']['walk_away_rate']:.1f}%", "of bosses walked away\nwhen following it", BLUE),
        ("172", "automated tests\n(pytest)", SKY),
    ], "Every offer and every \"that's above our budget\" sharpens the estimate."), 8),
    ("07_tech", chips_scene("TECH", "Built with", [
        ("Python 3", BLUE), ("Pyodide / WebAssembly", BLUE), ("Bayesian inference", AMBER), ("Expected value", AMBER),
        ("Monte Carlo", AMBER), ("pytest + ruff", SKY), ("PWA (offline)", GREEN), ("Capacitor APK", GREEN),
        ("GitHub Actions", GREEN), ("Hugging Face", GREEN),
    ], ["No server: the Python runs in your browser, even offline",
        "Install it on your phone from the live link"]), 7),
    ("08_outro", outro_scene(
        ["cd 13-salary-negotiation", "pip install -e .", "negotiate play --coach"],
        [("Live: huggingface.co/spaces/imraghava/salary-negotiation", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Salary Negotiation Simulator")
