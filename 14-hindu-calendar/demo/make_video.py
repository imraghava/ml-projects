"""Render demo.mp4 / demo.gif for project 14 from the reports and the recorded frames."""

import json
import os
import sys
import textwrap

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GREEN, PANEL, SKY, WHITE, appear, bars_scene, bullets_scene, chips_scene,
    flow_scene, footer, image, main, outro_scene, rrect, stats_scene, text, title_scene,
)

FIT = json.load(open(os.path.join(HERE, "..", "reports", "moon_fit.json")))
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


CURVE = {r["terms"]: r for r in FIT["learning_curve"]}
SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 14  ·  JAVA + LEARNED MOON MODEL", "Hindu Calendar (Panchang)",
                             ["Tithi, nakshatra and festivals for your city,",
                              "computed from the Sun and Moon in your browser."]), 5),
    ("02_idea", bullets_scene("THE IDEA", "A calendar that follows the Moon", [
        ("A tithi is each 12 degrees the Moon gains on the Sun", AMBER),
        ("Festivals fall on a tithi of a lunar month, at sunrise or evening", AMBER),
        ("The Moon wobbles by up to 6 degrees, so it must be placed precisely", BLUE),
        ("A regression model learns those wobbles from 26 years of data", GREEN),
    ], "Written in Java, compiled to JavaScript, installable on your phone."), 7),
    ("03_flow", flow_scene("WHAT'S INSIDE", "From the sky to a calendar day", [
        ("Learned Moon", "52 wobbles fitted\nby least squares", AMBER),
        ("Sun + sunrise", "Meeus formulas,\nper city", WHITE),
        ("Five limbs", "tithi, nakshatra,\nyoga, karana, vara", WHITE),
        ("Lunar month", "new moon to new moon,\nAdhika months", WHITE),
        ("Festivals", "24 lunar rules +\nMakar Sankranti", GREEN),
        ("TeaVM", "Java to JavaScript,\nruns offline", BLUE),
    ]), 8),
    ("04_app", app_scene, 0.4 + TICK * len(SEQ) + 1.0),
    ("05_learning", bars_scene("THE ML PART", "Error falls as the model learns more wobbles",
                               "Average Moon position error on 25 years it never saw (2026-2050), in arcminutes: shorter is better",
                               [(f"{k} terms", CURVE[k]["test_rms_arcmin"], GREEN if k == 52 else BLUE)
                                for k in (8, 16, 32, 52)],
                               lambda v: f"{v:.2f}'", CURVE[8]["test_rms_arcmin"] * 1.05,
                               callout=(f"{CURVE[52]['test_rms_arcmin']:.2f}'", "average error with all 52 terms,",
                                        f"down from {CURVE[0]['test_rms_arcmin'] / 60:.1f} degrees with none")), 8),
    ("06_results", stats_scene("RESULTS", "Checked against a published calendar", [
        ("25/25", "festival dates match\nNew Delhi 2026", GREEN),
        ("23/25", "match in a held-out\nyear and US city", AMBER),
        (f"<{FIT['tithi_timing_error_minutes_worst']:.0f} min", "worst error in a\ntithi end time", BLUE),
        ("11", "automated tests\n(JUnit)", SKY),
    ], "Two held-out misses are honest: one rule not implemented, one overfit to 2026."), 8),
    ("07_tech", chips_scene("TECH", "Built with", [
        ("Java 17", BLUE), ("TeaVM", BLUE), ("Least squares", AMBER), ("NumPy", AMBER), ("PyEphem", AMBER),
        ("JUnit 5", SKY), ("Maven", SKY), ("PWA (offline)", GREEN), ("Capacitor APK", GREEN),
        ("GitHub Actions", GREEN), ("Hugging Face", GREEN),
    ], ["No server: Java runs in your browser, even offline",
        "17 cities, or your own location"]), 7),
    ("08_outro", outro_scene(
        ["cd 14-hindu-calendar", "mvn package", "python3 scripts/build_site.py"],
        [("Live: huggingface.co/spaces/imraghava/hindu-calendar", SKY)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Hindu Calendar (Panchang)")
