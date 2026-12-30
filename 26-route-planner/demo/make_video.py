"""Render demo.mp4 / demo.gif for project 26 from the reports and the recorded frames (run capture_frames.py first)."""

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


T = RES["test"]
D, S, L, A = T["Dijkstra"], T["A* straight line"], T["A* learned"], T["A* landmarks (ALT)"]
pct = lambda s: s["mean_expanded"] / D["mean_expanded"] * 100  # noqa: E731
assert RES["model"]["set"] == 0 and abs(RES["model"]["lambda"] - 0.95) < 1e-9, "update the labels: a different model was picked"

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 26  ·  C++ + WEBASSEMBLY + A* SEARCH", "City Route Planner",
                             ["Dijkstra vs A* on Chicago's real streets.",
                              "Can a learned guess make the search smarter?"]), 5),
    ("02_idea", bullets_scene("THE IDEA", "Why A* needs a good guess", [
        ("Dijkstra explores in every direction, even behind you", RED),
        ("A* adds a guess of the time left, and explores less", AMBER),
        ("The textbook guess (straight line at top speed) is far too low", BLUE),
        ("So learn the guess from 40,000 exact travel times", GREEN),
    ], "All of it C++, compiled to your browser with WebAssembly."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From city data to a tested guess", [
        ("Chicago data", "City street\ncenterlines", WHITE),
        ("The graph", f"{RES['graph']['intersections']:,} intersections,\none-way streets", WHITE),
        ("Exact times", "backward Dijkstra,\n40,000 examples", AMBER),
        ("Learned guess", "least squares +\nsafety factor", AMBER),
        ("Test once", f"{RES['split']['test_trips']:,} held-out\ntrips", GREEN),
        ("WebAssembly", "C++ in\nthe browser", BLUE),
    ]), 7),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_bars", bars_scene("HELD-OUT TEST", "Nodes explored per trip",
                           f"Mean over {D['trips']:,} trips whose destinations were never used for training",
                           [("Dijkstra", D["mean_expanded"], RED), ("A* straight line", S["mean_expanded"], AMBER),
                            ("A* learned", L["mean_expanded"], GREEN), ("A* landmarks", A["mean_expanded"], SKY)],
                           lambda v: f"{v:,.0f}", 18000), 9),
    ("06_bars2", bars_scene("THE PRICE OF A BETTER GUESS", "Routes that are the fastest one",
                            "A learned guess is sometimes too high; then A* can settle for a slower route",
                            [("Dijkstra", D["optimal_pct"], RED), ("A* straight line", S["optimal_pct"], AMBER),
                             ("A* learned", L["optimal_pct"], GREEN), ("A* landmarks", A["optimal_pct"], SKY)],
                            lambda v: f"{v:.1f}%", 100), 7),
    ("07_results", stats_scene("RESULTS", "Measured honestly", [
        (f"{pct(L):.1f}%", "of Dijkstra's work\nwith the learned guess", GREEN),
        (f"{pct(S):.1f}%", "with the textbook\nstraight-line guess", AMBER),
        (f"+{L['mean_extra_pct']:.2f}%", "mean extra drive time\n(learned)", RED),
        (f"{pct(A):.1f}%", "landmarks: exact,\nand the winner", SKY),
    ], f"Learned guess: {RES['model']['features']} × {RES['model']['weights'][0]:.1f} s/km × {RES['model']['lambda']:.2f}, "
       "picked on validation trips. Landmarks need 4.5 MB of tables."), 8),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("C++17", BLUE), ("Emscripten", BLUE), ("WebAssembly", BLUE), ("A* search", AMBER),
        ("Dijkstra", AMBER), ("Landmarks (ALT)", AMBER), ("Least squares", GREEN), ("PWA (offline)", GREEN),
        ("Capacitor APK", SKY), ("GitHub Actions", SKY), ("Hugging Face", SKY),
    ], ["No server: every search runs in your browser, offline after one visit",
        "CI re-trains from scratch and checks the browser matches the native build"]), 6),
    ("09_outro", outro_scene(
        ["cd 26-route-planner", "scripts/test.sh --train", "scripts/build_wasm.sh"],
        [("Live: huggingface.co/spaces/imraghava/route-planner", SKY)]), 5),
]

if __name__ == "__main__":
    main(SCENES, HERE, "City Route Planner")
