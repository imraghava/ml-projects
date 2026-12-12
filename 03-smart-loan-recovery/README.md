# Smart Loan Recovery System

**Predict which borrowers will default, then decide the most cost-effective way to recover each loan.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4%2B-orange) ![XGBoost](https://img.shields.io/badge/XGBoost-2.x-green) ![tests](https://img.shields.io/badge/tests-11%20passing-brightgreen)

## 🎬 Demo (70 seconds)

[![Project demo: problem, approach, live run, results](demo/demo.gif)](demo/demo.mp4)

▶️ **[Watch the full-quality video (MP4)](demo/demo.mp4)**. It covers the problem, the pipeline, a live run, model results, business impact and the tech stack.

---

## In one minute (for non-technical readers)

Lenders spend money chasing overdue loans through reminders, phone calls, field visits and legal notices. Most teams decide who gets which action using a simple rule: *"the later the payment, the harder we push."* That rule ignores **how likely** someone is to default and **how much** is actually at stake.

This project replaces that rule with a model-driven decision:

1. A machine-learning model estimates each borrower's **probability of default**.
2. A decision engine weighs that probability against the **loan balance** and the **cost of each collection action**, then picks the action with the best expected return.

**Result on 5,000 held-out loans:**

| Strategy | Net value recovered | vs. current rules |
|---|---:|---:|
| **Model-driven (this project)** | **$2.01M** | **+43.6% (+$610K)** |
| Rule-based on days past due (typical today) | $1.40M | — |
| Call everyone | $1.41M | +0.8% |
| Auto-reminder for everyone | $0.77M | −45.4% |
| Perfect foresight (theoretical ceiling) | $2.43M | +73.7% |

The model-driven policy captures **83% of the theoretical maximum** while sending costly field visits and legal notices only where the numbers justify them.

![Strategy comparison](reports/figures/strategy_comparison.png)

> **Data note:** public credit datasets could not be used in this build environment, so the project ships with a **synthetic portfolio generator** (20,000 loans, realistic schema, non-linear default behaviour). The whole pipeline runs on real data by pointing `data.path` in `configs/default.yaml` at a CSV with the same columns. The dollar figures show how the method works, not a real lender's results.

---

## Architecture

```mermaid
flowchart LR
    A[Loan portfolio<br/>CSV or synthetic] --> B[Schema validation]
    B --> C[Domain features<br/>LTI, coverage, burden, DPD flags]
    C --> D1[Logistic regression<br/>scaled + one-hot]
    C --> D2[XGBoost<br/>+ isotonic calibration]
    D1 & D2 --> E{5-fold CV<br/>champion selection}
    E --> F[Calibrated P default]
    F --> G[Expected-value policy<br/>P × balance × recovery − cost]
    G --> H[Action per borrower]
    H --> I[Reports, figures,<br/>model artefact]
```

## Technical approach

### 1. Feature engineering
Raw fields are augmented with the ratios a credit analyst actually reasons about: loan-to-income, outstanding-balance ratio, collateral coverage, 30/90+ DPD flags, and **payment burden** (amortised instalment ÷ income). This happens in a stateless `DomainFeatures` transformer inside the sklearn `Pipeline`, so training, cross-validation and inference all use identical logic and there is no leakage.

### 2. Modelling and champion selection
Two candidates are trained:

- **Logistic regression** on scaled numerics and one-hot categoricals: transparent, and fast to explain to risk and compliance teams.
- **XGBoost** with class weighting, wrapped in `CalibratedClassifierCV` (isotonic), because class weighting improves ranking but distorts probabilities.

The champion is chosen by **5-fold stratified CV PR-AUC on the training set only**. The test set is used once, for final reporting.

| Model | CV PR-AUC | Test ROC-AUC | Test PR-AUC | KS | Brier |
|---|---:|---:|---:|---:|---:|
| **Logistic regression (champion)** | **0.501** | **0.847** | **0.502** | **0.548** | **0.066** |
| XGBoost (calibrated) | 0.470 | 0.840 | 0.489 | 0.538 | 0.067 |

**Finding:** with well-engineered domain features, the linear model matched and slightly beat gradient boosting. The engineered ratios and DPD threshold flags already capture most of the non-linearity. The pipeline lets the evidence decide rather than defaulting to the more complex model. That also brings a practical advantage: lending decisions under fair-lending and model-risk regulation favour models whose coefficients can be explained.

| ROC | Calibration |
|---|---|
| ![ROC](reports/figures/roc_curve.png) | ![Calibration](reports/figures/calibration.png) |

### 3. Why calibration matters here
The decision engine multiplies the predicted probability by dollar amounts. A model that ranks well but says 30% when the truth is 10% would over-escalate and waste money. Brier score and the calibration curve are therefore first-class metrics next to AUC.

### 4. Cost-aware recovery policy
For each borrower and each action *a*:

```
E[value | a] = P(default) × outstanding_balance × recovery_rate(a) − cost(a)
```

| Action | Cost | Recovery rate on defaulted balance |
|---|---:|---:|
| No action | $0 | 5% |
| Automated reminder | $2 | 18% |
| Agent call | $45 | 38% |
| Field visit | $180 | 52% |
| Legal notice | $650 | 61% |

Costs and recovery rates are configuration, not code. A collections team can plug in its own numbers without touching the model.

Resulting action mix on the test set: 42% reminder, 23% agent call, 19% no action, 13% field visit, 3% legal notice.

---

## Project structure

```
03-smart-loan-recovery/
├── configs/default.yaml        # data, model and business-cost settings
├── src/loan_recovery/
│   ├── data.py                 # synthetic generator, loader, schema validation
│   ├── features.py             # domain features + preprocessing pipelines
│   ├── train.py                # CV champion selection, evaluation, artefacts
│   ├── policy.py               # expected-value decision engine + baselines
│   ├── evaluate.py             # metrics (AUC, PR-AUC, KS, Brier) and figures
│   └── cli.py                  # `loan-recovery train | predict`
├── tests/                      # unit tests + end-to-end smoke test
├── demo/                       # demo video, GIF preview, script that renders them
└── reports/                    # metrics.json, strategy table, figures
```

## Run it

```bash
cd 03-smart-loan-recovery
pip install -e ".[dev]"

loan-recovery train                         # ~5 s on a laptop; writes reports/ and models/
loan-recovery predict new_loans.csv         # adds p_default + recommended_action
pytest -q                                   # 11 tests
```

## Design decisions

- **Pipelines end to end:** no preprocessing outside sklearn objects, so the saved artefact cannot drift from training logic.
- **Champion and challenger:** a fixed model choice is replaced by CV-based selection, ready for a stacked challenger in the next project.
- **Configuration over code:** business costs live in YAML, owned by the business rather than the ML team.
- **Tested decision logic:** unit tests assert that the policy maximises expected value, escalates high-risk large balances and leaves small low-risk loans alone.

## Limitations and next steps

- Recovery rates are fixed per action. A real deployment would model **uplift per borrower** from historical treatment data (causal or uplift modelling).
- No capacity constraints yet. Agent and field teams have limited hours, so the policy should become an optimisation under budget.
- Planned follow-ups in this repo: feature selection (#1), stacked ensemble (#4), packaging (#8), Docker and FastAPI serving (#6), and Airflow retraining (#7), all built on this model.
