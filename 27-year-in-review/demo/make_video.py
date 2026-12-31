"""Render demo.mp4 / demo.gif for project 27 from the reports and the recorded frames (run capture_frames.py first)."""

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
REPO = json.load(open(os.path.join(HERE, "..", "data", "repo.json")))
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
SEQ = [s for s in STEPS for _ in range(s["hold"] * HOLD)]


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


T, CL, NB = RES["test"], RES["clustering"], RES["neighbours"]
P = REPO["projects"]
LINES = sum(sum(p["loc"].values()) for p in P)
LANGS = len({p["language"] for p in P})
assert CL["k_chosen"] == 3, "update the labels: a different k was picked"

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 27  ·  PYTHON + SQL  ·  PYODIDE + DUCKDB-WASM", "2026 Year in Review",
                             [f"{len(P)} AI projects, counted with SQL and grouped by a Python model.",
                              "And a model's view of what to build next."]), 5),
    ("02_idea", bullets_scene("THE IDEA", "Two questions at the end of a year", [
        ("What did I build? That's counting: SQL on the repo's own git history", BLUE),
        ("What should I build next? That's a judgement: a small text model", AMBER),
        ("TF-IDF + k-means, written from scratch in Python, groups the READMEs", GREEN),
        (f"Tested honestly on {T['ideas']} planned ideas it never saw", SKY),
    ], "Both engines run in your browser: DuckDB-WASM and Pyodide."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From git history to a ranked to-do list", [
        ("Git snapshot", f"{REPO['total_commits']} commits, frozen\nat Dec 30", WHITE),
        ("SQL tables", "projects, lines,\ncommits, plans", BLUE),
        ("Dashboard", "8 queries in\nDuckDB-WASM", BLUE),
        ("TF-IDF", f"{RES['data']['vocabulary']:,} weighted words\nfrom the READMEs", AMBER),
        ("k-means", "groups, picked by\nsilhouette, no labels", AMBER),
        ("Held-out test", f"{T['ideas']} planned ideas,\nscored once", GREEN),
    ]), 7),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_bars", bars_scene("HELD-OUT TEST", "Name the family of a new idea",
                           f"{T['ideas']} one-line ideas planned for January; labels written before the model",
                           [("Nearest family centre (this model)", 100 * T["model_accuracy"], GREEN),
                            ("Most shared words (no weighting)", 100 * T["overlap_accuracy"], AMBER),
                            ("Always the biggest family", 100 * T["majority_accuracy"], GRAY)],
                           lambda v: f"{v:.1f}%", 100,
                           (f"{100 * T['model_accuracy_seen']:.1f}%", f"on the {T['ideas_in_seen_families']} ideas in families it has seen",
                            "2 image ideas have no built project to learn from, so they count as wrong")), 9),
    ("06_bars2", bars_scene("GROUPS, NO LABELS", "Do the groups match the families?",
                            "Adjusted Rand index (1 = the same split, 0 = chance)",
                            [("README words, k = 3", CL["ari_vs_families"], GREEN),
                             ("Programming language", CL["baseline_language_ari"], AMBER),
                             ("Random groups", CL["baseline_random_ari"], GRAY)],
                            lambda v: f"{v:.3f}", 1.0,
                            ("Honest", "One group's top words are android, install, apk:",
                             "it partly found the README template of the daily projects")), 8),
    ("07_results", stats_scene("RESULTS", "Measured honestly", [
        (f"{len(P)}", f"projects in {LANGS} languages\n{LINES:,} lines", BLUE),
        (f"{100 * T['model_accuracy']:.1f}%", "families right on\nheld-out ideas", GREEN),
        (f"{100 * NB['precision_at_3']:.1f}%", "of nearest neighbours\nin the same family", AMBER),
        (f"{CL['silhouette']['3']:.3f}", "best silhouette:\nthe groups overlap", RED),
    ], f"Biggest gap planned: {T['most_novel'][0]['title']} (novelty {T['most_novel'][0]['novelty']:.3f})."), 8),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("Python", BLUE), ("SQL", BLUE), ("DuckDB-WASM", BLUE), ("Pyodide", BLUE), ("TF-IDF", AMBER),
        ("k-means", AMBER), ("Silhouette", AMBER), ("Adjusted Rand", AMBER), ("Nearest centroid", GREEN),
        ("PWA (offline)", GREEN), ("Capacitor APK", SKY), ("GitHub Actions", SKY), ("Hugging Face", SKY),
    ], ["No server: SQL and Python both run in your browser, offline after one visit",
        "CI rebuilds the snapshot from git and checks every number"]), 6),
    ("09_outro", outro_scene(
        ["cd 27-year-in-review", "pip install -e \".[dev]\" && pytest -q", "review experiments"],
        [("Live: huggingface.co/spaces/imraghava/year-in-review", SKY)]), 5),
]

if __name__ == "__main__":
    main(SCENES, HERE, "2026 Year in Review")
