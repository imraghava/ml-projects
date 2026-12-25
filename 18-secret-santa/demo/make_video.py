"""Render demo.mp4 / demo.gif for project 18 from the reports and the recorded frames (run capture_frames.py first)."""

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


T, B, M, F, S = RES["test"], RES["bigger_groups"], RES["big_groups_monte_carlo"], RES["fairness"], RES["sample_group"]
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 18  ·  R + WEBR + CONSTRAINT SOLVING", "Secret Santa Matcher",
                             ["Fair draws with your rules (couples, last year),",
                              "shown as loops of givers. R, in your browser."]), 5),
    ("02_idea", bullets_scene("THE IDEA", "A paper hat isn't fair", [
        ("Redraw if you pull your partner, restart if stuck: valid, but lopsided", AMBER),
        ("A fair draw picks one of ALL valid draws, each equally likely", BLUE),
        ("So R counts them, exactly, and samples from that count", BLUE),
        ("Too many people to count? A trained model estimates it", GREEN),
    ], "Written in R, running in your browser with webR, installable on your phone."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From a list of names to a fair draw", [
        ("Names + rules", "couples, households,\nlast year", WHITE),
        ("Matching", "augmenting paths;\nHall's theorem", AMBER),
        ("Count", f"DP over subsets,\nexact to {RES['exact_max']}", WHITE),
        ("Sample", "uniform, walking\nthe table back", WHITE),
        ("Estimate", "lm() for big\ngroups", GREEN),
        ("webR", "R in WebAssembly,\nin the browser", BLUE),
    ]), 8),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_bars", bars_scene("FAIRNESS", f"Largest gap from the fair chance, {F['groups']} held-out groups",
                           f"Percentage points, mean over groups, {F['draws_per_group']:,} draws each (lower is fairer)",
                           [("Paper hat", F["hat_mean_max_gap"] * 100, RED),
                            ("Swap chain (big groups)", F["mcmc_mean_max_gap"] * 100, AMBER),
                            ("This app, exact sampler", F["exact_mean_max_gap"] * 100, GREEN)],
                           lambda v: f"{v:.1f} pts", max(F["hat_mean_max_gap"] * 100 * 1.1, 1)), 8),
    ("06_bars2", bars_scene("THE ML PART", f"Estimating the number of valid draws: {B['people']['min']}-{B['people']['max']} people",
                            f"Mean error in bits on {B['groups']} groups bigger than any in training (lower is better)",
                            [("Poisson rule of thumb", B["poisson"]["mae_bits"], GRAY),
                             ("Row product", B["row_product"]["mae_bits"], AMBER),
                             ("Learned model (lm)", B["model"]["mae_bits"], GREEN)],
                            lambda v: f"{v:.2f} bits", max(B["poisson"]["mae_bits"] * 1.1, 0.2)), 8),
    ("07_results", stats_scene("RESULTS", "Held-out tests", [
        (f"{T['model']['mae_bits']:.2f} bits", f"error, {T['people']['min']}-{T['people']['max']} people\n(row product {T['row_product']['mae_bits']:.2f})", GREEN),
        (f"{M['model']:.2f} bits", f"error, 20-40 people\n(row product {M['row_product']:.2f})", AMBER),
        (f"{S['worst']['hat'] * 100:.1f}%", f"hat: {S['worst']['giver']} -> {S['worst']['recipient']}\n(fair: {S['worst']['fair'] * 100:.1f}%)", RED),
        ("16", "automated tests\n(native R + webR)", SKY),
    ], "Honest: the groups are simulated, and big groups are checked against Monte Carlo."), 8),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("R 4", BLUE), ("webR (WebAssembly)", BLUE), ("Bipartite matching", AMBER), ("Hall's theorem", AMBER),
        ("Subset DP", AMBER), ("lm()", GREEN), ("Monte Carlo", GREEN), ("PWA (offline)", GREEN),
        ("Capacitor APK", SKY), ("GitHub Actions", SKY), ("Hugging Face", SKY),
    ], ["No server: R itself runs in your browser, offline after one visit",
        "CI re-trains in native R and checks the numbers match"]), 7),
    ("09_outro", outro_scene(
        ["cd 18-secret-santa", "npm ci && scripts/test.sh --train", "python3 scripts/build_site.py"],
        [("Live: huggingface.co/spaces/imraghava/secret-santa", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Secret Santa Matcher")
