# Drift-Aware Retraining Pipeline with Apache Airflow

**An Airflow 3 pipeline that watches the [project 03](../03-smart-loan-recovery) loan model every month. It validates new data, detects drift and miscalibration, retrains a challenger and promotes it only when it's measurably better. In a simulated economic shock it recovers $900K more than a model that's never retrained.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![Airflow](https://img.shields.io/badge/Apache%20Airflow-3.4-017CEE) ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4%2B-orange) ![tests](https://img.shields.io/badge/tests-10%20passing-brightgreen)

## 🎬 Demo

[![Demo video](demo/demo.gif)](demo/demo.mp4)

▶️ **[Watch the video (MP4)](demo/demo.mp4)**

![The DAG in the Airflow 3 UI: month 7 took the retrain branch](docs/airflow-graph-month7.png)

## ▶️ Try it yourself

**1. The 12-month simulation (2 minutes, no Airflow needed).** This runs the exact same step functions the DAG calls:

```bash
git clone https://github.com/imraghava/ml-projects.git && cd ml-projects
pip install -e 03-smart-loan-recovery -e "07-airflow-retraining[dev]"
cd 07-airflow-retraining
retrain simulate          # prints a month-by-month table, writes reports/figures/timeline.png
pytest -q                 # 9 pipeline tests (+1 DAG test when Airflow is installed)
```

**2. The real Airflow DAG**

```bash
pip install "apache-airflow==3.4.1" --constraint \
  "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.11.txt"
export AIRFLOW_HOME=~/airflow RETRAIN_HOME=~/retrain_home AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__CORE__DAGS_FOLDER=$PWD/dags
airflow db migrate
airflow dags test loan_model_retraining 2026-01-01 --conf '{"month": 1}'   # calm month → skip
airflow dags test loan_model_retraining 2026-07-01 --conf '{"month": 7}'   # shock month → retrain
airflow standalone     # UI at http://localhost:8080 → DAG "loan_model_retraining" → Graph
```

---

## In one minute (for non-technical readers)

A credit model is trained on yesterday's economy. When conditions change, it keeps confidently using the old patterns. In this simulation, an economic shock starts in month 6 and defaults climb from 10% to 33%, but the frozen model still predicts **20%**. The collections team under-reacts, and money is lost.

This pipeline checks the model every month, like a health check-up:

1. **Is the new data valid?** Wrong columns, impossible values or unknown categories stop the run before anything is trained on bad data.
2. **Has the world changed?** It compares this month's borrowers with the model's training data, and the model's predictions with what actually happened.
3. **If so, train a challenger** on the most recent months and test it on data it hasn't seen.
4. **Promote it only if it's genuinely better**; otherwise keep the current model and log why.

**Result:** the pipeline raised no false alarms in the 5 calm months, spotted the shock in its first month and promoted 4 new models. By month 12 it predicts **30.5%** defaults (actual 33.1%), versus **19.5%** for the frozen model, and recovered **$900,929 more** over the year.

![Timeline](reports/figures/timeline.png)

## The DAG

```mermaid
flowchart LR
    A[bootstrap<br/>first model if registry empty] --> B[extract<br/>month's loans]
    B --> C[validate<br/>schema · nulls · ranges · categories]
    C -->|bad data| X[[fail fast<br/>no retries]]
    C --> D[monitor<br/>PSI drift · calibration · ROC-AUC]
    D --> E{decide<br/>branch}
    E -->|needed| F[retrain<br/>challenger on last 2 months]
    E -->|stable| G[skip_retrain]
    F --> H{Brier better<br/>and ROC-AUC not worse?}
    H -->|yes| I[promote · new drift baseline]
    H -->|no| J[register as rejected]
    I & J & G --> K[report<br/>runs.jsonl]
```

- **TaskFlow API** (`@dag`, `@task`, `@task.branch`) with a typed `month` param, `max_active_runs=1`, retries for transient failures, and `AirflowFailException` for bad data, so invalid data is **not retried**.
- **Thin DAG, testable core:** `dags/loan_model_retraining.py` only wires steps together. All logic lives in the `retrain` package and is unit-tested without Airflow, and `retrain simulate` replays the same functions.
- **File-based model registry:** `versions/<n>/model.joblib` plus `history.json` with production, archived and rejected states, the training months and the reason for every version.
- **Verified for real:** the DAG ran end to end in Airflow 3.4.1 for months 1–9 with decisions identical to the simulation, and CI repeats a calm and a shock month on every change (`.github/workflows/airflow.yml`).

## Month by month

| Month | Shock | Max PSI | Actual default | Predicted (pipeline) | Predicted (frozen) | Decision | Trigger |
|---:|---:|---:|---:|---:|---:|---|---|
| 1–5 | 0 | ≤ 0.006 | 9.4–9.7% | 9.5–10.1% | same | skip | stable |
| 6 | 0.17 | 0.024 | 12.6% | 11.1% | 11.1% | rejected | ROC-AUC 0.798 < 0.847 baseline |
| 7 | 0.33 | 0.068 | 14.3% | 12.6% | 12.6% | **promoted** | ROC-AUC 0.766 |
| 8 | 0.50 | 0.039 | 20.3% | 15.5% | 14.1% | rejected | calibration gap |
| 9 | 0.67 | 0.089 | 23.4% | 16.6% | 15.5% | **promoted** | calibration gap |
| 10 | 0.83 | 0.033 | 27.6% | 24.3% | 17.0% | **promoted** | calibration gap |
| 11 | 1.00 | 0.045 | 31.4% | 27.5% | 19.2% | **promoted** | calibration gap |
| 12 | 1.00 | 0.009 | 33.1% | **30.5%** | **19.5%** | skip | stable (gap +2.5%) |

The "predicted" columns show the model in production *during* that month, before any retraining that month triggered.

## What I learned (the interview-worthy part)

1. **Feature drift alone would have missed this shock.** PSI never crossed 0.10, because credit scores and debt-to-income shifted gradually and the baseline resets after each promotion. The pipeline caught it through **calibration** (predicted vs. actual default rate) and **ROC-AUC**. Monitor the model's outputs, not just its inputs.
2. **Pick monitoring metrics that don't move with the base rate.** My first version used PR-AUC, which is noisy month to month and *rises* when defaults rise. It raised false alarms in months 2 and 4, before the shock, and hid the real damage. ROC-AUC is base-rate invariant, and calibration directly measures the error that costs money.
3. **Promote on a proper scoring rule.** The Brier score rewards both ranking and calibration, plus a guard that ROC-AUC can't fall. Two of six challengers were rejected; month 6's challenger was trained when the shock had barely started.
4. **Validate before you train.** Bad data fails the run with `AirflowFailException` (no retries) instead of quietly producing a worse model.

## Project structure

```
07-airflow-retraining/
├── dags/loan_model_retraining.py   # Airflow 3 TaskFlow DAG (thin wiring)
├── src/retrain/
│   ├── pipeline.py   # simulated source, validation, PSI, registry, train/score, retrain + promote rules
│   ├── runner.py     # stateful steps over RETRAIN_HOME (used by the DAG and the simulation)
│   ├── simulate.py   # 12-month replay vs. a frozen model + timeline chart
│   └── cli.py        # retrain simulate
├── tests/            # 9 pipeline tests + DAG structure test (runs when Airflow is installed)
├── docs/             # Airflow UI screenshots
└── reports/          # simulation.json + timeline chart
```

## Limitations and next steps

- Labels arrive instantly here. Real defaults appear months later, so production would monitor drift and score distributions immediately, and evaluate performance once labels mature.
- The registry is file-based. Swap in MLflow Model Registry and load the production version in the project 06 API by version.
- Add champion/challenger **shadow scoring** in the API before promotion, and alerting (Slack or email) on rejected or failed runs.

**Tech:** Apache Airflow 3.4 (TaskFlow, branching, params, trigger rules), Python, scikit-learn, pandas, NumPy, PSI drift detection, Brier score, project 03's expected-value policy, pytest, ruff, GitHub Actions.
