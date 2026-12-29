"""Render demo.mp4 / demo.gif for project 24 from the reports and the recorded frames (run capture_frames.py first)."""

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


T = {x["rule"]["kind"]: x for x in RES["test"]}
V = {(x["rule"]["kind"], x["rule"]["param"]): x for x in RES["validation"]}
OB = RES["test_one_boat_promise"]
BEST = RES["best"]
GAIN = T[BEST["kind"]]["learned"]["mean_profit"] / T["open"]["learned"]["mean_profit"]
SHORT = {"open": "No rules", "quota": "Quota 20%", "tax": "Tax 0.50/t", "fines": "Fines (8)", "closure": "Closed < 60 t"}
assert BEST["kind"] == "quota" and BEST["param"] == 0.2, "update the labels: the rule finder picked something else"
for k, x in T.items():
    assert abs(x["rule"]["param"] - {"open": 0, "quota": 0.2, "tax": 0.5, "fines": 8, "closure": 60}[k]) < 1e-9, k

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 24  ·  SCALA + SCALA.JS + Q-LEARNING", "Tragedy of the Commons",
                             ["Five AI fishers share one lake.",
                              "Which rule stops the collapse?"]), 5),
    ("02_idea", bullets_scene("THE IDEA", "Why a shared lake gets emptied", [
        ("One more boat always pays for its owner", RED),
        ("The cost of an empty lake is shared by all five", AMBER),
        ("Each fisher is its own Q-learning agent", BLUE),
        ("A rule finder tests 23 rule settings, measured on new lakes", GREEN),
    ], "All of it plain Scala, compiled to your browser by Scala.js."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From a simulated lake to a tested rule", [
        ("The lake", "logistic growth,\ngood & bad years", WHITE),
        ("5 fishers", "Q-learning,\nown profit only", AMBER),
        ("Rules", "quota, tax, fines,\nclosed season", WHITE),
        ("Rule finder", "23 settings,\npicked on validation", AMBER),
        ("Test once", f"{RES['config']['test_lakes']} held-out\nlakes", GREEN),
        ("Scala.js", "Scala in\nthe browser", BLUE),
    ]), 7),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_bars", bars_scene("HELD-OUT TEST", "Money made under each rule",
                           f"All five learning fishers over 50 seasons, mean of {T['open']['learned']['lakes']} test runs",
                           [(SHORT[k], T[k]["learned"]["mean_profit"], GREEN if k == BEST["kind"] else RED if k == "open" else BLUE)
                            for k in ["open", "tax", "closure", "fines", "quota"]]
                           + [("One-boat promise", OB["mean_profit"], GRAY)],
                           lambda v: f"{v:.1f}", 600), 9),
    ("06_bars2", bars_scene("WHAT THE FISHERS LEARNED", "Fines work only when they are big",
                            "Share of boats sent over the one-boat limit, validation lakes",
                            [(f"Fine {p:g} per extra boat", V[("fines", p)]["learned"]["over_limit_pct"],
                              GREEN if p == 8 else AMBER if p >= 2 else RED)
                             for p in [0.5, 1.0, 2.0, 4.0, 8.0]],
                            lambda v: f"{v:.1f}%", 50), 7),
    ("07_results", stats_scene("RESULTS", "Measured honestly", [
        (f"{T['open']['learned']['collapse_pct']:.1f}%", "of lakes emptied\nwith no rules", RED),
        ("0", f"collapses in {T['quota']['learned']['lakes']} runs\nunder the 20% quota", GREEN),
        (f"{GAIN:.1f}×", "the money of\nno rules", AMBER),
        ("15", "tests, on the JVM\nand in Scala.js", SKY),
    ], f"Myopic fishers empty {T['open']['greedy']['collapse_pct']:.0f}% of lakes. Under the quota, learning adds little "
       f"({T['quota']['learned']['mean_profit']:.1f} vs {T['quota']['greedy']['mean_profit']:.1f})."), 8),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("Scala 3", BLUE), ("Scala.js", BLUE), ("scala-cli", BLUE), ("Q-learning", AMBER),
        ("Multi-agent", AMBER), ("Game theory", AMBER), ("Agent-based model", GREEN), ("PWA (offline)", GREEN),
        ("Capacitor APK", SKY), ("GitHub Actions", SKY), ("Hugging Face", SKY),
    ], ["No server: the training runs in your browser, offline after one visit",
        "CI re-trains every rule from scratch and checks the numbers match"]), 6),
    ("09_outro", outro_scene(
        ["cd 24-tragedy-commons", "scripts/test.sh --train", "python3 scripts/build_site.py"],
        [("Live: huggingface.co/spaces/imraghava/tragedy-commons", SKY)]), 5),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Tragedy of the Commons")
