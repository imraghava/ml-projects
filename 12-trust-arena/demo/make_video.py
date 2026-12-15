"""Render demo.mp4 / demo.gif for project 12 from reports/results.json and the recorded frames."""

import json
import os
import sys
import textwrap

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GREEN, MUTED, PANEL, RED, SKY, WHITE, appear, bars_scene, bullets_scene, chips_scene,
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


evo = R["evolution"]["0.05"]
per = {p["opponent"]: p for p in R["perOpponent"]}
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 12  ·  TYPESCRIPT + AI", "Trust Arena",
                             ["Game theory you can play: would you trust a stranger",
                              "you'll meet again? And can an AI learn to?"]), 5),
    ("02_idea", bullets_scene("THE IDEA", "Why do selfish people cooperate?", [
        ("One-off deal: betraying always pays more", RED),
        ("Meet again, and today's betrayal costs you tomorrow", AMBER),
        ("So trust can be the smart, selfish move", GREEN),
        ("'Repeated games': #20 on the game-theory list", BLUE),
    ], "Trust Arena lets you play it, run Axelrod's tournament, and watch an AI learn."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "Four tabs, all in the browser", [
        ("Play", "10 rounds vs a\nmystery opponent", WHITE),
        ("Detector", "Bayesian AI reads\nyour strategy", AMBER),
        ("Tournament", "Axelrod's 1980\nround robin", WHITE),
        ("Evolution", "who survives over\n200 generations", WHITE),
        ("AI learns", "Q-learning, from\nzero to strategy", GREEN),
    ]), 8),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_learning", bars_scene("THE AI'S PROGRESS", "Points per round after 3,000 practice games",
                               "Same Q-learning AI, trained against each opponent separately (5 = best possible)",
                               [(f"vs {k}", per[k]["lastCurve"], GREEN if per[k]["lastCurve"] > per[k]["firstCurve"] + 0.5 else BLUE)
                                for k in ["Always Trust", "Tit for Two Tats", "Tit for Tat", "Grudger", "Always Betray"]],
                               lambda v: f"{v:.2f}", 5.0,
                               callout=(f"{per['Grudger']['firstCurve']:.2f}→{per['Grudger']['lastCurve']:.2f}", "vs Grudger:", "learned not to betray")), 7),
    ("06_results", stats_scene("RESULTS", "What the simulations show", [
        (R["tournaments"]["0"][0]["name"], "wins the tournament\nwith no mistakes", GREEN),
        (f"{evo[0]['share'] * 100:.0f}%", f"{evo[0]['name']}'s share\nafter 200 generations", GREEN),
        (f"{R['detector']['tiedCorrect'] * 100:.0f}%", "detector: right answer\nis top (or tied)", BLUE),
        ("18", "automated tests\n(Vitest)", AMBER),
    ], "With 5% mistakes, the one-off tournament is a near-tie, yet forgiveness wins evolution."), 8),
    ("07_tech", chips_scene("TECH", "Built with", [
        ("TypeScript 7", BLUE), ("Vite 8", BLUE), ("Vitest", BLUE), ("Q-learning", AMBER), ("Bayesian inference", AMBER),
        ("Replicator dynamics", AMBER), ("SVG charts", SKY), ("GitHub Actions", GREEN), ("Hugging Face", GREEN), ("Playwright", GREEN),
    ], ["No server, no tracking: everything runs in your browser",
        "Seeded random numbers: every experiment repeats exactly"]), 7),
    ("08_outro", outro_scene(
        ["cd 12-trust-arena", "npm install", "npm run dev"],
        [("Live: huggingface.co/spaces/imraghava/trust-arena", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Trust Arena")
