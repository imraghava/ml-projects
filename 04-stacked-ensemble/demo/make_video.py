"""Render demo.mp4 / demo.gif for project 04. Run after `stacking run`."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GRAY, GREEN, RED, SKY, WHITE, bars_scene, bullets_scene, chips_scene, figure_scene, flow_scene,
    main, outro_scene, stats_scene, terminal_scene, title_scene,
)

M = json.load(open(os.path.join(HERE, "..", "reports", "metrics.json")))
P, N = M["Project 03 portfolio"], M["Non-linear portfolio"]
FIG = os.path.join(HERE, "..", "reports", "figures")
pp, pn = P["cv"]["paired_vs_champion"], N["cv"]["paired_vs_champion"]
gain = N["policy_net_value"]["Stacked ensemble"] - N["policy_net_value"]["Logistic regression"]
loss = P["policy_net_value"]["Logistic regression"] - P["policy_net_value"]["Stacked ensemble"]

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 04  ·  MACHINE LEARNING", "Stacked Ensemble Challenger",
                             ["A complex model has to earn its place in production.",
                              "Promote only if it wins: statistically and in dollars."]), 5),
    ("02_problem", bullets_scene("THE QUESTION", "Is the fancy model actually better?", [
        ("Stacking combines models; a referee learns whom to trust", BLUE),
        ("It wins Kaggle, but costs more to run, explain and maintain", AMBER),
        ("CV scores are noisy: small gaps are often luck", RED),
        ("A model that scores better can still make less money", RED),
    ], "So: a fair, paired contest against project 03's champion."), 7),
    ("03_flow", flow_scene("THE CONTEST", "Champion / challenger, done properly", [
        ("Same folds", "every model scored on\nidentical CV splits", WHITE),
        ("Out-of-fold stack", "meta-learner trained only\non unseen predictions", WHITE),
        ("Corrected t-test", "Nadeau–Bengio: accounts\nfor overlapping folds", WHITE),
        ("Held-out test", "5,000 loans,\nused exactly once", WHITE),
        ("Dollar check", "project 03 recovery policy:\nnet value recovered", AMBER),
        ("Decision", "promote only if stats\nAND money agree", GREEN),
    ]), 7),
    ("04_run", terminal_scene("LIVE RUN", "Two portfolios, one command", [
        (0.5, "cmd", "stacking run"),
        (1.4, "out", "== Project 03 portfolio (default rate 9.8%)"),
        (1.9, "out", f"   challenger wins {pp['wins']}/{pp['folds']} folds · PR-AUC gain {pp['mean_gain']:+.3f} · "
                     f"p = {pp['p_value']:.2f}"),
        (2.4, "out", f"   net recovery: champion ${P['policy_net_value']['Logistic regression']:,.0f} · "
                     f"stack ${P['policy_net_value']['Stacked ensemble']:,.0f}"),
        (2.9, "warn", f"   decision: {P['decision']}"),
        (3.8, "out", "== Non-linear portfolio (default rate 15.3%)"),
        (4.3, "out", f"   challenger wins {pn['wins']}/{pn['folds']} folds · PR-AUC gain {pn['mean_gain']:+.3f} · "
                     f"p = {pn['p_value']:.4f}"),
        (4.8, "out", f"   net recovery: champion ${N['policy_net_value']['Logistic regression']:,.0f} · "
                     f"stack ${N['policy_net_value']['Stacked ensemble']:,.0f}"),
        (5.3, "ok", f"   decision: {N['decision']}"),
        (6.3, "cmd", "pytest -q"),
        (7.0, "ok", "5 passed"),
    ], "Same code, opposite decisions: the data decides, not the hype"), 9),
    ("05_p03", figure_scene("PORTFOLIO 1 · MOSTLY LINEAR", "The stack loses, so keep the champion",
                            [os.path.join(FIG, "paired_folds_p03.png")],
                            f"Wins {pp['wins']}/{pp['folds']}, p = {pp['p_value']:.2f}, and ${loss:,.0f} less "
                            "recovered. XGBoost even gets a negative weight.", 430), 7),
    ("06_nl", figure_scene("PORTFOLIO 2 · THRESHOLDS + INTERACTIONS", "The stack wins every fold, so promote",
                           [os.path.join(FIG, "paired_folds_nonlinear.png")],
                           f"Wins {pn['wins']}/{pn['folds']}, p = {pn['p_value']:.4f}, "
                           f"+${gain:,.0f} recovered on the test set", 430), 7),
    ("07_pr", bars_scene("NON-LINEAR PORTFOLIO", "Cross-validated PR-AUC", "Mean over 5 folds (higher is better)", [
        ("Logistic regression", N["cv"]["mean"]["Logistic regression"]["pr_auc"], GRAY),
        ("XGBoost", N["cv"]["mean"]["XGBoost"]["pr_auc"], SKY),
        ("Random forest", N["cv"]["mean"]["Random forest"]["pr_auc"], SKY),
        ("Stacked ensemble", N["cv"]["mean"]["Stacked ensemble"]["pr_auc"], GREEN),
    ], lambda v: f"{v:.3f}", 0.6, ("Insight:", "the stack matches or beats the best single model",
                                   "without knowing in advance which model that is")), 7),
    ("08_stack", chips_scene("TECH", "How it's built", [
        ("Python", BLUE), ("StackingClassifier", BLUE), ("XGBoost", BLUE), ("Random forest", BLUE),
        ("Repeated stratified CV", GREEN), ("Corrected t-test", GREEN), ("Out-of-fold meta-learner", GREEN),
        ("Expected-value policy", GREEN), ("pytest · 5 tests", AMBER), ("SciPy", AMBER), ("GitHub Actions", AMBER),
        ("Builds on project 03", AMBER),
    ], ["Promotion needs both: statistical significance and more money recovered",
        "Same contest code works for any future challenger model",
        "Honest outcome reporting: a losing challenger is a valid result"]), 7),
    ("09_outro", outro_scene([
        "git clone https://github.com/imraghava/ml-projects",
        "cd ml-projects && pip install -e 03-smart-loan-recovery",
        'pip install -e "04-stacked-ensemble[dev]"',
        "cd 04-stacked-ensemble && stacking run",
    ], [("github.com/imraghava/ml-projects/tree/main/04-stacked-ensemble", BLUE)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Stacked Ensemble Challenger")
