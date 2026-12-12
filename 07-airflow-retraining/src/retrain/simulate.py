"""Replay 12 months through the exact DAG steps, next to a model that is never retrained."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .pipeline import Registry, score, shock_level  # noqa: E402
from .runner import bootstrap, extract, monitor, report, retrain_step, validate_step  # noqa: E402


def run(home: str | Path = "/tmp/retrain_sim", out_dir: str | Path = "reports", months: int = 12) -> dict:
    home, out = Path(home), Path(out_dir)
    shutil.rmtree(home, ignore_errors=True)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    bootstrap(home)
    static_model, _ = Registry(home / "registry").current()  # frozen copy: what happens with no pipeline

    rows = []
    for m in range(1, months + 1):
        extract(home, m)
        validate_step(home, m)
        mon = monitor(home, m)
        res = retrain_step(home, m, mon["reason"]) if mon["retrain"] else None
        row = report(home, m, mon, res)
        row["static"] = score(static_model, pd.read_csv(home / "batches" / f"month_{m:02d}.csv"))
        row["shock"] = shock_level(m)
        rows.append(row)

    history = Registry(home / "registry").history
    summary = {
        "months": rows,
        "registry": [{k: e[k] for k in ("version", "status", "trained_on_months", "reason")} for e in history],
        "retrains": sum(r["decision"] != "skip" for r in rows),
        "promotions": sum(r["decision"] == "promoted" for r in rows),
        "final_month": {
            "actual_rate": rows[-1]["live"]["actual_rate"],
            "pipeline_predicted_rate": rows[-1]["live"]["predicted_rate"],
            "static_predicted_rate": rows[-1]["static"]["predicted_rate"],
            "pipeline_brier": rows[-1]["live"]["brier"],
            "static_brier": rows[-1]["static"]["brier"],
        },
        "extra_value_vs_static": round(sum(r["live"]["net_value"] - r["static"]["net_value"] for r in rows), 2),
        "extra_value_after_shock": round(
            sum(r["live"]["net_value"] - r["static"]["net_value"] for r in rows if r["shock"] > 0), 2
        ),
    }
    (out / "simulation.json").write_text(json.dumps(summary, indent=2))
    plot(rows, out / "figures" / "timeline.png")
    return summary


def plot(rows: list[dict], path: Path) -> None:
    m = [r["month"] for r in rows]
    fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(9, 8.4), sharex=True, gridspec_kw={"height_ratios": [1.2, 1, 0.8]})
    a1.plot(m, [r["live"]["actual_rate"] for r in rows], "o-", color="#111827", lw=2.2, label="actual default rate")
    a1.plot(
        m,
        [r["static"]["predicted_rate"] for r in rows],
        "o--",
        color="#ef4444",
        lw=1.8,
        label="predicted: never retrained",
    )
    a1.plot(
        m,
        [r["live"]["predicted_rate"] for r in rows],
        "o--",
        color="#2563eb",
        lw=1.8,
        label="predicted: retraining pipeline",
    )
    for r in rows:
        if r["decision"] == "promoted":
            a1.axvline(r["month"] + 0.5, color="#16a34a", ls=":", lw=1.4)
    a1.set_ylabel("default rate")
    a1.set_title(
        "Does the model know defaults are rising? (green dotted = new model promoted)",
        loc="left",
        fontweight="bold",
        fontsize=11,
    )
    a1.legend(frameon=False, loc="upper left", fontsize=9)

    cum, total = [], 0.0
    for r in rows:
        total += r["live"]["net_value"] - r["static"]["net_value"]
        cum.append(total / 1000)
    a2.bar(m, cum, color=["#16a34a" if v >= 0 else "#ef4444" for v in cum])
    a2.axhline(0, color="#6b7280", lw=1)
    a2.set_ylabel("$ thousands")
    a2.set_title(
        "Cumulative extra net recovery: pipeline vs. never retrained", loc="left", fontweight="bold", fontsize=11
    )

    colors = {"skip": "#d1d5db", "promoted": "#16a34a", "rejected": "#f59e0b"}
    a3.bar(m, [r["max_psi"] for r in rows], color=[colors[r["decision"]] for r in rows])
    a3.axhline(0.10, color="#6b7280", ls="--", lw=1)
    a3.set_ylabel("max PSI")
    a3.set_title(
        "Drift vs. production training data (grey skip · green promoted · amber rejected)",
        loc="left",
        fontweight="bold",
        fontsize=10,
    )
    a3.set_xticks(m)
    a3.set_xlabel("month (economic shock begins in month 6)")
    for a in (a1, a2, a3):
        a.spines[["top", "right"]].set_visible(False)
        a.axvspan(5.5, m[-1] + 0.5, color="#fef3c7", alpha=0.35, lw=0)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
