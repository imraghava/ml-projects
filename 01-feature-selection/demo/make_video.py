"""Render demo.mp4 / demo.gif for project 01. Run after `featsel run`."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GRAY, GREEN, RED, SKY, bars_scene, bullets_scene, chips_scene, figure_scene, main, outro_scene,
    stats_scene, terminal_scene, title_scene,
)

M = json.load(open(os.path.join(HERE, "..", "reports", "metrics.json")))
R = M["methods"]
FIG = os.path.join(HERE, "..", "reports", "figures")
rec = R["Recommended: filters → stability"]
allc = R["All columns"]

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 01  ·  MACHINE LEARNING", "Feature Selection at Scale",
                             ["536 columns in, 6 columns out:", "the real drivers kept, all 500 junk columns dropped."]), 5),
    ("02_problem", bullets_scene("THE PROBLEM", "Feature stores are full of junk columns", [
        ("36 real loan features, buried under 500 junk columns", AMBER),
        ("300 pure noise, 60 near-constant flags, 50 random flags", RED),
        ("90 near-duplicate copies of real features", RED),
        ("Junk makes models slower, harder to explain, often less accurate", AMBER),
    ], "I generated the junk, so every method can be graded against the truth."), 7),
    ("03_run", terminal_scene("LIVE RUN", "Seven selection methods, one command", [
        (0.5, "cmd", "featsel run"),
        (1.4, "out", f"12,000 loans · {M['data']['columns']} columns · default rate 9.8%"),
        (2.0, "out", f"All columns              kept {allc['kept']:>3} · junk {allc['junk_kept']:>3} · AUC {allc['logreg']['roc_auc']:.3f}"),
        (2.5, "out", f"XGBoost importance       kept {R['XGBoost gain importance']['kept']:>3} · junk "
                     f"{R['XGBoost gain importance']['junk_kept']:>3} · AUC {R['XGBoost gain importance']['logreg']['roc_auc']:.3f}"),
        (3.0, "out", f"L1 / Lasso               kept {R['L1 / Lasso logistic']['kept']:>3} · junk "
                     f"{R['L1 / Lasso logistic']['junk_kept']:>3} · AUC {R['L1 / Lasso logistic']['logreg']['roc_auc']:.3f}"),
        (3.5, "ok", f"Filters -> stability     kept {rec['kept']:>3} · junk {rec['junk_kept']:>3} · AUC {rec['logreg']['roc_auc']:.3f}"),
        (4.4, "ok", "kept: debt_to_income, credit_score, missed_payments_12m,"),
        (4.8, "ok", "      collateral_coverage, is_30_dpd, is_90_dpd"),
        (5.8, "cmd", "pytest -q"),
        (6.6, "ok", "6 passed"),
    ], "Every kept column is a genuine driver of default in the data generator"), 9),
    ("04_methods", figure_scene("RESULTS", "Columns kept vs. accuracy that remains",
                                [os.path.join(FIG, "methods.png")],
                                "Red = junk that slipped through. The recommended pipeline keeps none.", 420), 8),
    ("05_stats", stats_scene("HEADLINE", "Less data, better model", [
        (f"{allc['kept']} → {rec['kept']}", "columns", BLUE),
        ("0", "junk or duplicate\ncolumns kept", GREEN),
        (f"{allc['logreg']['roc_auc']:.3f} → {rec['logreg']['roc_auc']:.3f}", "test ROC-AUC\n(logistic regression)", GREEN),
        ("6 / 6", "kept columns that are\ntrue drivers", AMBER),
    ], "XGBoost holds steady (0.844 → 0.841) while training on 1% of the columns."), 7),
    ("06_insight", bars_scene("KEY INSIGHT", "L1 can't tell a feature from its near-duplicate",
                              "Redundant copies kept (of 90). Lower is better.", [
                                  ("All columns", allc["redundant_kept"], GRAY),
                                  ("XGBoost importance", R["XGBoost gain importance"]["redundant_kept"], GRAY),
                                  ("L1 / Lasso", R["L1 / Lasso logistic"]["redundant_kept"], GRAY),
                                  ("Stability selection alone", R["Stability selection (L1 bootstrap)"]["redundant_kept"], SKY),
                                  ("Correlation filter first", rec["redundant_kept"], GREEN),
                              ], lambda v: f"{v:.0f}", 90,
                              ("Fix:", "remove near-duplicates before L1, then keep only what",
                               "survives 30 bootstrap resamples (stability selection)")), 8),
    ("07_curve", figure_scene("ACCURACY VS. COLUMNS", "The sweet spot is 10–20 columns",
                              [os.path.join(FIG, "auc_vs_k.png")],
                              "Every method peaks early, then accuracy falls as junk is added back", 430), 7),
    ("08_stack", chips_scene("TECH", "How it's built", [
        ("Python", BLUE), ("scikit-learn", BLUE), ("XGBoost", BLUE), ("pandas · NumPy", BLUE),
        ("L1 logistic + CV", GREEN), ("Stability selection", GREEN), ("Permutation importance", GREEN),
        ("Correlation filter", GREEN), ("pytest · 6 tests", AMBER), ("ruff", AMBER), ("GitHub Actions CI", AMBER),
        ("matplotlib reports", AMBER),
    ], ["No leakage: selectors only ever see the training split",
        "Graded against known ground truth, not just AUC",
        "Builds on the loan dataset from project 03"]), 7),
    ("09_outro", outro_scene([
        "git clone https://github.com/imraghava/ml-projects",
        "cd ml-projects && pip install -e 03-smart-loan-recovery",
        'pip install -e "01-feature-selection[dev]"',
        "cd 01-feature-selection && featsel run",
    ], [("github.com/imraghava/ml-projects/tree/main/01-feature-selection", BLUE)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Feature Selection at Scale")
