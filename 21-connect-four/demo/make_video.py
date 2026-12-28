"""Render demo.mp4 / demo.gif for project 21 from the reports and the recorded frames (run capture_frames.py first)."""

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


D = {d["depth"]: d for d in RES["duels"]}
PR = {p["depth"]: p for p in RES["pruning"]}
W = {w["feature"]: w["weight"] for w in RES["model"]["weights"]}
P = RES["prediction"]
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 21  ·  LUA + FENGARI + MINIMAX", "Connect Four vs AI",
                             ["Minimax search with alpha-beta pruning,",
                              "and a learned model that judges the board."]), 5),
    ("02_idea", bullets_scene("THE IDEA", "A game AI has two jobs", [
        ("Look ahead: try every move and reply (minimax)", BLUE),
        ("Skip what can't matter: alpha-beta pruning", BLUE),
        ("Judge where the search stops: learned from self-play", AMBER),
        ("Test: same search, same depth, only the judgement differs", GREEN),
    ], "All of it plain Lua, running in your browser with Fengari."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From self-play games to a smarter judge", [
        ("Self-play", f"{RES['training']['games']:,} games,\nnoisy bots", WHITE),
        ("Features", "13, incl.\nodd/even threats", WHITE),
        ("The model", "logistic\nregression", AMBER),
        ("Search", "negamax +\nalpha-beta", AMBER),
        ("Test once", f"{RES['config']['openings']} held-out\nopenings", GREEN),
        ("Fengari", "Lua in a\nWeb Worker", BLUE),
    ]), 7),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_bars", bars_scene("HELD-OUT TEST", "Learned vs hand-written evaluation",
                           f"Share of points for the learned model, same search depth, {D[2]['games']} games per depth",
                           [(f"Look ahead {d}", D[d]["learned_score"], GREEN if D[d]["learned_score"] > 50 else RED)
                            for d in sorted(D)],
                           lambda v: f"{v:.1f}%", 100), 9),
    ("06_bars2", bars_scene("WHAT IT LEARNED", "Where a threat sits matters",
                            "Weight of a red unfinished four, by row (logit of \"red wins\")",
                            [("Red threat, odd row", W["red threats on odd rows"], GREEN),
                             ("Red threat, even row", W["red threats on even rows"], GRAY)],
                            lambda v: f"{v:.3f}", 0.6), 7),
    ("07_results", stats_scene("RESULTS", "Measured honestly", [
        (f"{D[5]['learned_score']:.1f}%", "of the points at depth 5\nvs hand-written", GREEN),
        (f"{D[1]['learned_score']:.1f}%", "at depth 1: it loses\n(said plainly)", RED),
        (f"{PR[6]['alphabeta_centre_first']:,}", f"positions at depth 6\n(minimax {PR[6]['minimax']:,})", BLUE),
        ("15", "automated tests\n(Lua + Fengari)", SKY),
    ], f"Prediction log loss {P['learned']['log_loss']:.4f} vs {P['hand']['log_loss']:.4f} bits: labels come from noisy bot games."), 8),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("Lua 5.4 / 5.3", BLUE), ("Fengari", BLUE), ("Web Worker", BLUE), ("Minimax", AMBER),
        ("Alpha-beta", AMBER), ("Logistic regression", GREEN), ("Self-play", GREEN), ("PWA (offline)", GREEN),
        ("Capacitor APK", SKY), ("GitHub Actions", SKY), ("Hugging Face", SKY),
    ], ["No server: Lua runs in your browser, offline after one visit",
        "CI re-trains from scratch and checks the numbers match"]), 6),
    ("09_outro", outro_scene(
        ["cd 21-connect-four", "npm ci && scripts/test.sh --train", "python3 scripts/build_site.py"],
        [("Live: huggingface.co/spaces/imraghava/connect-four", SKY)]), 5),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Connect Four vs AI")
