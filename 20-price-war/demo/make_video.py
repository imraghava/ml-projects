"""Render demo.mp4 / demo.gif for project 20 from the reports and the recorded frames (run capture_frames.py first)."""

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


TICK, HOLD = 0.4, 2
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


T, MK, CH = RES["test"], RES["market"], RES["tuning"]["chosen"]
Q, Z, BR = T["qlearn"], T["memoryless"], T["best_response"]
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 20  ·  PHP + PHP-WASM + Q-LEARNING", "Price War Simulator",
                             ["Two AI shops learn their prices by trial and error.",
                              "Do they compete, or learn to keep prices high?"]), 5),
    ("02_idea", bullets_scene("THE IDEA", "Can pricing algorithms learn to collude?", [
        (f"Competitive (Nash) price ${MK['nash_price']:.2f}; a cartel would charge ${MK['monopoly_price']:.2f}", BLUE),
        ("Each shop is a Q-learning agent that remembers last round's prices", BLUE),
        ("Nobody tells them to cooperate, and they never talk", AMBER),
        ("The test: undercut one shop and see if the other punishes it", GREEN),
    ], "Rebuilds the experiment of Calvano et al., American Economic Review 2020."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From a market model to a learned price war (or truce)", [
        ("Market", "logit demand,\n15 prices", WHITE),
        ("Two shops", "Q-tables,\n225 situations", WHITE),
        ("Learning", "explore, then\nexploit", AMBER),
        ("Tune", f"seeds 1-25:\nalpha {CH['alpha']}", AMBER),
        ("Test once", "100 fresh\nseeds", GREEN),
        ("php-wasm", "PHP in a\nWeb Worker", BLUE),
    ]), 7),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_bars", bars_scene("HELD-OUT TEST", "How close to monopoly profit do they get?",
                           "Profit gain on 100 fresh runs: 0% = competitive profit, 100% = a monopoly's",
                           [("Best-response bots", BR["gain"], GRAY),
                            ("Q-learning, remembers prices", Q["gain"], GREEN),
                            ("Q-learning, no memory", Z["gain"], AMBER)],
                           lambda v: f"{v:.1f}%", 100), 8),
    ("06_bars2", bars_scene("THE UNDERCUT TEST", "High prices are not proof. Punishment is.",
                            "Share of the 100 test pairs where a one-round price cut is punished the next round",
                            [("Q-learning, no memory", Z["punished"], AMBER),
                             ("Q-learning, remembers prices", Q["punished"], GREEN)],
                            lambda v: f"{v:.0f}%", 100), 8),
    ("07_results", stats_scene("RESULTS", "Measured honestly", [
        (f"{Q['gain']:.1f}%", f"profit gain, held-out\n(best response {BR['gain']:.1f}%)", GREEN),
        (f"{Q['punished']:.0f}%", f"punish a cut\n(no memory {Z['punished']:.0f}%)", BLUE),
        (f"{Q['cut_pays']:.0f}%", f"a cut pays off\n(no memory {Z['cut_pays']:.0f}%)", AMBER),
        ("13", "automated tests\n(PHP + php-wasm)", SKY),
    ], "Honest: a simulated textbook market, and settings chosen on separate tuning seeds."), 8),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("PHP 8.3", BLUE), ("php-wasm", BLUE), ("Web Worker", BLUE), ("Q-learning", AMBER),
        ("Multi-agent RL", AMBER), ("Game theory", GREEN), ("Nash equilibrium", GREEN), ("PWA (offline)", GREEN),
        ("Capacitor APK", SKY), ("GitHub Actions", SKY), ("Hugging Face", SKY),
    ], ["No server: PHP itself runs in your browser, offline after one visit",
        "CI re-trains from scratch and checks the numbers match"]), 6),
    ("09_outro", outro_scene(
        ["cd 20-price-war", "npm ci && scripts/test.sh --train", "python3 scripts/build_site.py"],
        [("Live: huggingface.co/spaces/imraghava/price-war", SKY)]), 5),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Price War Simulator")
