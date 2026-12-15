"""Render demo.mp4 / demo.gif for project 11 from reports/metrics.json and the CI-recorded frames."""

import json
import os
import sys
import textwrap

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GREEN, MUTED, PANEL, SKY, WHITE, appear, bars_scene, bullets_scene, chips_scene,
    flow_scene, footer, image, main, outro_scene, rrect, stats_scene, text, title_scene,
)

M = json.load(open(os.path.join(HERE, "..", "reports", "metrics.json")))
FRAMES = os.path.join(HERE, "frames")
STEPS = json.load(open(os.path.join(FRAMES, "steps.json")))
SMALL = os.path.join(HERE, "composed")
SHOT_W, SHOT_H = 880, 550
A = M["postings_analyzer"]


def shot(frame: int) -> str:
    """The recorded JPEG, resized once to its on-screen size and saved as PNG for cairo."""
    out = os.path.join(SMALL, f"{frame:03d}.png")
    if not os.path.exists(out):
        os.makedirs(SMALL, exist_ok=True)
        Image.open(os.path.join(FRAMES, f"{frame:03d}.jpg")).convert("RGB").resize((SHOT_W, SHOT_H), Image.LANCZOS).save(out)
    return out


TICK = 0.16
HOLD = 5
SEQ = [s for s in STEPS for _ in range(1 if s["hold"] == 1 else s["hold"] * HOLD)]


def app_scene(c, t):
    a = appear(t, 0.1)
    text(c, "LIVE DEMO  ·  THE REAL APP AND MODEL, RECORDED IN CI", 50, 50, 15, BLUE, a, "bold")
    step = SEQ[min(int(max(0.0, t - 0.4) / TICK), len(SEQ) - 1)]
    image(c, shot(step["frame"]), 40, 90, h=SHOT_H, alpha=appear(t, 0.2, 0.4))
    rrect(c, 945, 250, 300, 230, 16, PANEL, a)
    lines = textwrap.wrap(step["caption"], 19)
    y0 = 365 - (len(lines) - 1) * 16
    for i, line in enumerate(lines):
        text(c, line, 1095, y0 + i * 32, 22, WHITE, a, "bold", "center")
    footer(c)


held, pf = M["held_out"], M["postings_family"]
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 11  ·  C# + ML.NET", "JobPilot",
                             ["A free job application tracker for anyone,",
                              "with an ML.NET assistant that reads job postings."]), 5),
    ("02_problem", bullets_scene("THE PROBLEM", "Job hunting is a spreadsheet nobody enjoys", [
        ("Dozens of applications across sites, emails and notes", AMBER),
        ("Every posting hides pay, remote rules and skills in a wall of text", AMBER),
        ("Hard to tell which jobs fit you, and which skills to add", BLUE),
        ("Applications go quiet and nobody follows up", BLUE),
    ], "So: one board, and a model that reads each posting for you."), 7),
    ("03_flow", flow_scene("HOW IT WORKS", "Paste a posting, get the facts in milliseconds", [
        ("Tracker page", "board kept in your\nbrowser only", WHITE),
        ("ML.NET model", "job family\n(22 families)", AMBER),
        ("O*NET lookup", "exact occupation,\npreparation, pay link", WHITE),
        ("Rules", "pay, remote, type,\nexperience, skills", WHITE),
        ("Your resume", "match score and\nmissing skills", GREEN),
    ]), 8),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_title_vs_text", bars_scene("WHAT THE MODEL READS", "Job family accuracy on 47 hand-written postings",
                                    "The same ML.NET model, given different parts of the posting",
                                    [("Posting text only", pf["by_posting"], MUTED), ("Title only", pf["by_title"], BLUE),
                                     ("Title 70% + text 30%", pf["both"], GREEN)],
                                    lambda v: f"{v * 100:.1f}%", 1.0,
                                    callout=("Titles", "carry most", "of the signal")), 7),
    ("06_results", stats_scene("RESULTS", "Measured on postings it never trained on", [
        (f"{A['family']} of {A['total']}", "postings: right\njob family", GREEN),
        (f"{A['occupation']} of {A['total']}", "exact O*NET\noccupation found", GREEN),
        (f"{A['pay_found']} of {A['with_pay']}", "postings with pay:\npay read correctly", BLUE),
        (f"{M['ms_per_posting']:.1f} ms", "to analyze\none posting", AMBER),
    ], f"Held-out O*NET titles: {held['title']['accuracy'] * 100:.0f}% right family, "
       f"{held['title']['top3'] * 100:.0f}% in the top 3 ({held['title']['rows']:,} titles)."), 8),
    ("07_lessons", bullets_scene("WHAT TESTING TAUGHT ME", "Honest misses, and fixes", [
        ("'Line Cook' is listed under 3 occupations: posting text breaks the tie", BLUE),
        ("'Account Executive' read as advertising: a truly ambiguous title", AMBER),
        ("'$2M budget' is not pay: the parser skips millions and billions", GREEN),
        ("The demo suggested nursing skills to an electrician: fixed", GREEN),
    ], "Every step runs in CI: build, train, 50 C# tests, demo recording, parity check, deploy."), 9),
    ("08_tech", chips_scene("TECH", "Built with", [
        ("C#", BLUE), (".NET 10", BLUE), ("ASP.NET Core", BLUE), ("ML.NET 6", AMBER), ("L-BFGS logistic regression", AMBER),
        ("TF-IDF search", AMBER), ("O*NET 31.0 (78K rows)", GREEN), ("xUnit · 50 tests", GREEN), ("GitHub Actions", GREEN),
        ("Python host + Gradio", SKY), ("Hugging Face", SKY), ("Playwright", SKY),
    ], ["Same page, same model: ASP.NET Core on your laptop, Python + C# scorer on Hugging Face",
        "Your jobs never leave your browser"]), 7),
    ("09_outro", outro_scene(
        ["cd 11-job-tracker", "dotnet run --project src/JobPilot.Web", "open http://localhost:5000"],
        [("Live: huggingface.co/spaces/imraghava/job-tracker", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "JobPilot")
