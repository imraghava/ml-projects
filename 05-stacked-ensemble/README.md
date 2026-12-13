# Stacked Ensemble: a Champion/Challenger Test

**A stacked ensemble challenges the production model from [project 03](../03-smart-loan-recovery). It's promoted only if it wins in paired cross-validation, passes a significance test *and* makes more money.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![scikit-learn](https://img.shields.io/badge/scikit--learn-StackingClassifier-orange) ![XGBoost](https://img.shields.io/badge/XGBoost-2.x-green) ![tests](https://img.shields.io/badge/tests-5%20passing-brightgreen)

## 🎬 Demo

[![Demo video](demo/demo.gif)](demo/demo.mp4)

▶️ **[Watch the video (MP4)](demo/demo.mp4)**

## ▶️ Try it yourself (about 10 minutes)

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects
pip install -e 03-smart-loan-recovery              # the champion model and loan data live here
pip install -e "05-stacked-ensemble[dev]"
cd 05-stacked-ensemble
stacking run              # ~8 min: paired CV on two portfolios, test scores, dollar value, decision
pytest -q                 # 5 tests
```

The output ends with a `decision` for each portfolio: `keep champion` or `promote challenger`. The charts are written to `reports/figures/`.

---

## In one minute (for non-technical readers)

"Stacking" combines several models: a referee model learns how much to trust each one. It wins Kaggle competitions, but in production a more complex model must **earn** its place. It costs more to run, explain and maintain.

So I set up a fair contest against project 03's simple, explainable champion (logistic regression), on two kinds of data:

| Portfolio | What drives default | Winner | Why |
|---|---|---|---|
| **Project 03 portfolio** | mostly smooth, additive effects | **Champion kept** | The stack won only 4 of 10 rounds (p = 0.44) and would recover **$9K less**. Complexity bought nothing. |
| **Non-linear portfolio** | thresholds and interactions ("high debt *and* high rate") | **Challenger promoted** | The stack won 5 of 5 rounds (p = 0.0008), +0.15 PR-AUC, recovering **$60K more**. |

**The lesson:** stacking isn't automatically better. It pays off when the problem has structure a simple model can't express, and a disciplined promotion process tells you which situation you're in.

## How the contest works

```mermaid
flowchart LR
    A[Loan portfolio] --> B[Train / test split]
    B --> C[Repeated stratified CV<br/>on train only]
    C --> D{Challenger beats champion?<br/>mean PR-AUC gain > 0<br/>corrected t-test p < 0.05}
    B --> E[Held-out test set<br/>used once]
    E --> F[Project 03 recovery policy<br/>net dollars recovered]
    D & F --> G{Promote only if<br/>both say yes}
```

- **Base learners:** logistic regression (the champion), XGBoost and random forest, each with project 03's domain-feature pipeline.
- **Stack:** scikit-learn `StackingClassifier` with `cv=5`, so the logistic-regression meta-learner is trained only on **out-of-fold** predictions. Each base model is judged on rows it never saw, which is what keeps stacking from overfitting.
- **Paired comparison:** every model is scored on the *same* folds, and the per-fold differences are tested with the **Nadeau–Bengio corrected resampled t-test**. CV folds overlap, so a plain t-test is overconfident; the correction inflates the variance by (1/k + n_test/n_train).
- **Business check:** both models' probabilities go through project 03's expected-value collection policy, measuring net dollars recovered on the test set.

## Results

### Project 03 portfolio: keep the champion

| Model | CV PR-AUC | Test PR-AUC | Test ROC-AUC | Test Brier |
|---|---:|---:|---:|---:|
| **Logistic regression (champion)** | **0.501** | 0.502 | **0.847** | **0.0659** |
| XGBoost | 0.470 | 0.495 | 0.844 | 0.0666 |
| Random forest | 0.482 | 0.486 | 0.840 | 0.0667 |
| Stacked ensemble | 0.499 | **0.503** | 0.846 | 0.0674 |

Paired CV: challenger wins **4/10** folds, mean gain −0.002, p = 0.44. Net recovery: $2,011,144 (champion) vs $2,002,055 (stack). The meta-learner gives XGBoost a **negative** weight (−0.10): it adds nothing the linear model doesn't already know.

![Paired folds — project 03 portfolio](reports/figures/paired_folds_p03.png)

### Non-linear portfolio: promote the challenger

| Model | CV PR-AUC | Test PR-AUC | Test ROC-AUC | Test Brier |
|---|---:|---:|---:|---:|
| Logistic regression (champion) | 0.401 | 0.387 | 0.765 | 0.1121 |
| XGBoost | 0.543 | 0.548 | **0.842** | **0.0949** |
| Random forest | 0.543 | 0.535 | 0.834 | 0.0969 |
| **Stacked ensemble** | **0.552** | **0.549** | 0.841 | 0.0959 |

Paired CV: challenger wins **5/5** folds, mean gain **+0.151**, p = 0.0008. Net recovery: $3,313,746 → **$3,373,396 (+$59,651)**. The meta-learner shifts its weight to the trees (XGBoost 0.67, random forest 0.49, logistic 0.03).

![Paired folds — non-linear portfolio](reports/figures/paired_folds_nonlinear.png)

Note that the stack edges out the best single model (XGBoost) in CV, 0.552 vs 0.543. Its real value is that it **matches the best base learner without anyone knowing in advance which one that is**.

## Project structure

```
05-stacked-ensemble/
├── src/stacking/
│   ├── data.py       # project 03 portfolio + a non-linear variant (same borrowers, different default logic)
│   ├── models.py     # base learners, StackingClassifier, champion
│   ├── evaluate.py   # paired repeated CV, corrected t-test, test scores, policy value, decision
│   └── cli.py        # stacking run
├── tests/            # 5 tests
└── reports/          # metrics.json + charts for both portfolios
```

**Tech:** Python, scikit-learn (`StackingClassifier`, `RepeatedStratifiedKFold`), XGBoost, random forest, SciPy (corrected t-test), pandas, matplotlib, pytest, ruff, GitHub Actions.
