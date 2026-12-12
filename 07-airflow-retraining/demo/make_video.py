"""Render demo.mp4 / demo.gif for project 07. Run after `retrain simulate`."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GRAY, GREEN, RED, WHITE, bars_scene, bullets_scene, chips_scene, figure_scene, flow_scene, main,
    outro_scene, stats_scene, terminal_scene, title_scene,
)

S = json.load(open(os.path.join(HERE, "..", "reports", "simulation.json")))
M = {r["month"]: r for r in S["months"]}
FIG = os.path.join(HERE, "..", "reports", "figures")
DOCS = os.path.join(HERE, "..", "docs")


def line(m):
    r = M[m]
    return (f"{m:>2}   PSI {r['max_psi']:.3f}   actual {r['live']['actual_rate']:>5.1%}   "
            f"predicted {r['live']['predicted_rate']:>5.1%}   {r['decision']:<8}")


SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 07  ·  MLOPS", "Drift-Aware Retraining",
                             ["An Apache Airflow pipeline that keeps a credit model",
                              "honest when the economy changes."]), 5),
    ("02_problem", bullets_scene("THE PROBLEM", "Models are trained on yesterday's economy", [
        ("An economic shock starts in month 6: defaults climb from 10% to 33%", RED),
        ("A frozen model keeps predicting ~20%: collections under-react", RED),
        ("Retraining blindly every month wastes effort and can make things worse", AMBER),
        ("Bad data must never reach training", AMBER),
    ], "So: validate, monitor, retrain, and promote only on evidence."), 7),
    ("03_dag", flow_scene("THE AIRFLOW DAG", "One run per month", [
        ("validate", "schema, nulls, ranges,\nunknown categories", WHITE),
        ("monitor", "PSI drift, calibration gap,\nROC-AUC vs. baseline", WHITE),
        ("decide (branch)", "retrain only if a\ntrigger fires", AMBER),
        ("retrain", "challenger on the\nlast 2 months", WHITE),
        ("promote?", "Brier better AND\nROC-AUC not worse", GREEN),
        ("report", "registry + run log:\nevery decision explained", WHITE),
    ]), 7),
    ("04_ui", figure_scene("REAL AIRFLOW 3.4 RUN", "Month 7: the shock is detected, so it retrains",
                           [os.path.join(DOCS, "airflow-graph-month7.png")],
                           "decide → retrain (success) · skip_retrain (skipped) · report", 200), 6),
    ("05_ui2", figure_scene("REAL AIRFLOW 3.4 RUN", "9 monthly runs: 0 failed tasks",
                            [os.path.join(DOCS, "airflow-overview.png")],
                            "Grid: the retrain task runs only in months where a trigger fired", 440), 6),
    ("06_sim", terminal_scene("12-MONTH REPLAY", "Same step functions, month by month", [
        (0.4, "cmd", "retrain simulate"),
        (1.2, "out", line(1)), (1.5, "out", line(5)),
        (2.0, "warn", line(6) + " ROC-AUC 0.798 < 0.847"),
        (2.5, "ok", line(7) + " ROC-AUC 0.766"),
        (3.0, "warn", line(8) + " calibration"),
        (3.5, "ok", line(9) + " calibration"),
        (4.0, "ok", line(10) + " calibration"),
        (4.5, "ok", line(11) + " calibration"),
        (5.0, "out", line(12) + " stable"),
        (5.8, "ok", f"retrains: {S['retrains']}  promotions: {S['promotions']}  "
                    f"extra net recovery: ${S['extra_value_vs_static']:,.0f}"),
    ], "No false alarms before the shock, caught in its first month"), 9),
    ("07_timeline", figure_scene("RESULT", "The pipeline tracks reality; the frozen model doesn't",
                                 [os.path.join(FIG, "timeline.png")],
                                 "Top: predicted vs. actual default rate · middle: extra dollars recovered", 450), 8),
    ("08_stats", stats_scene("MONTH 12", "After the shock", [
        (f"{S['final_month']['actual_rate']:.1%}", "actual\ndefault rate", WHITE),
        (f"{S['final_month']['pipeline_predicted_rate']:.1%}", "predicted by\nthe pipeline", GREEN),
        (f"{S['final_month']['static_predicted_rate']:.1%}", "predicted by the\nfrozen model", RED),
        (f"${S['extra_value_vs_static'] / 1000:,.0f}K", "extra net recovery\nover the year", GREEN),
    ], "Feature drift (PSI) alone never crossed its threshold: calibration caught it."), 7),
    ("09_stack", chips_scene("TECH", "How it's built", [
        ("Apache Airflow 3.4", BLUE), ("TaskFlow + branching", BLUE), ("Params + trigger rules", BLUE),
        ("Fail-fast validation", BLUE), ("PSI drift", GREEN), ("Calibration monitoring", GREEN),
        ("Brier-based promotion", GREEN), ("Model registry", GREEN), ("pytest · 10 tests", AMBER),
        ("airflow dags test in CI", AMBER), ("scikit-learn", AMBER), ("Builds on project 03", AMBER),
    ], ["Thin DAG, testable core: logic tested without Airflow",
        "Every model version records why it was trained and why it won or lost",
        "CI installs Airflow and runs a calm month and a shock month"]), 7),
    ("10_outro", outro_scene([
        "cd ml-projects && pip install -e 03-smart-loan-recovery -e 07-airflow-retraining",
        "cd 07-airflow-retraining && retrain simulate",
        "airflow dags test loan_model_retraining 2026-07-01 --conf '{\"month\": 7}'",
    ], [("github.com/imraghava/ml-projects/tree/main/07-airflow-retraining", BLUE)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Drift-Aware Retraining")
