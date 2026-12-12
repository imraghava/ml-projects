# Feature Selection at Scale: 536 Columns → 6

**Real feature stores are full of junk columns. This project finds the handful that matter, and proves it, because the ground truth is known.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4%2B-orange) ![XGBoost](https://img.shields.io/badge/XGBoost-2.x-green) ![tests](https://img.shields.io/badge/tests-6%20passing-brightgreen)

## 🎬 Demo

[![Demo video](demo/demo.gif)](demo/demo.mp4)

▶️ **[Watch the video (MP4)](demo/demo.mp4)**

## ▶️ Try it yourself (about 5 minutes)

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects
pip install -e 03-smart-loan-recovery            # this project builds on the loan dataset from project 03
pip install -e "01-feature-selection[dev]"
cd 01-feature-selection
featsel run                                      # ~3 min: runs 7 methods, writes reports/ (charts + metrics.json)
pytest -q                                        # 6 tests
```

What you'll see: a table of how many columns each method keeps, how much junk slips through, and the test AUC that remains. Then open `reports/figures/methods.png` and `reports/figures/auc_vs_k.png`.

---

## In one minute (for non-technical readers)

Companies collect hundreds of columns about each customer, and most of them are useless: random IDs, flags that are almost never set, or near-duplicates of other columns. Feeding all of them to a model makes it **slower, harder to explain and often less accurate**.

I took the 36 real loan features from [project 03](../03-smart-loan-recovery) and buried them under **500 junk columns**. Because I created the junk, I know the right answer, so every method can be graded.

**Result:** the recommended pipeline kept just **6 columns**, all genuine drivers of default, and **zero junk**. The model got *more* accurate in the process: test ROC-AUC rose from **0.813 → 0.853**.

![Methods compared](reports/figures/methods.png)

## The data

| Group | Columns | What it simulates |
|---|---:|---|
| Real loan features | 36 | credit score, debt-to-income, days past due, collateral coverage, one-hot categories… |
| Pure noise | 300 | random numbers with no signal |
| Near-constant | 60 | flags set on 0.25% of rows |
| Redundant copies | 90 | a real feature plus a little noise (correlation ≈ 0.99) |
| Random binary flags | 50 | unrelated yes/no fields |
| **Total** | **536** | 12,000 loans, 9.8% default rate |

## Results (held-out test set, 3,000 loans)

| Method | Columns kept | Junk kept | Redundant kept | ROC-AUC (logistic) | ROC-AUC (XGBoost) |
|---|---:|---:|---:|---:|---:|
| All columns | 536 | 410 | 90 | 0.813 | 0.844 |
| Filters (variance + correlation) | 385 | 350 | 0 | 0.837 | 0.839 |
| XGBoost gain importance | 168 | 104 | 57 | 0.844 | 0.848 |
| Permutation importance | 31 | 10 | 17 | **0.854** | 0.840 |
| L1 / Lasso logistic | 41 | 22 | 12 | 0.847 | 0.841 |
| Stability selection (L1 bootstrap) | 6 | 0 | **5** | 0.836 | 0.820 |
| **Recommended: filters → stability** | **6** | **0** | **0** | 0.853 | 0.841 |

The 6 columns kept, all of them real drivers in the data generator: `debt_to_income`, `credit_score`, `missed_payments_12m`, `collateral_coverage`, `is_30_dpd`, `is_90_dpd`.

## What I learned (the interview-worthy part)

1. **Filters alone can't find noise.** Variance and correlation filters remove constant columns and duplicates, but 350 noise columns sail through because they look like ordinary data.
2. **L1 picks arbitrarily among correlated columns.** Stability selection on raw data kept 6 columns, but 5 were *noisy copies* of the real ones. L1 can't tell a feature from its near-duplicate. Running the correlation filter **first** fixes that: same 6 columns, all originals, and +0.017 AUC.
3. **Tree importance is generous.** XGBoost gain gives small but non-zero credit to junk it split on by chance, so "above mean importance" still kept 104 junk columns.
4. **Fewer, cleaner features help linear models most.** Logistic regression gained +0.04 AUC. XGBoost was already robust to junk, so it ended about level (0.844 → 0.841) while training on 1% of the columns.

![AUC vs columns kept](reports/figures/auc_vs_k.png)

Accuracy peaks at **10–20 columns** for every ranking method and falls as junk is added back.

## How it works

- **No leakage:** every selector is fitted on the training split only. The test split is used once, for the final scores.
- **Ground-truth scoring:** each selection is graded on junk kept, redundant copies kept and real signal kept, not just AUC.
- **Recommended pipeline:** quasi-constant filter (top value > 99% of rows) → greedy correlation filter (|r| > 0.9, keeping the earlier, original column) → stability selection: L1 logistic on 30 random half-samples, keeping columns chosen in ≥ 70% of them, with C taken from 5-fold `LogisticRegressionCV`.
- **Version-safe:** uses scikit-learn's new `l1_ratio` API on ≥ 1.8 and falls back to `penalty="l1"` on older versions.

```
01-feature-selection/
├── src/featsel/
│   ├── data.py         # 536-column dataset with known signal / redundant / junk groups
│   ├── selectors.py    # filters, L1, XGBoost importance, permutation, stability selection
│   ├── evaluate.py     # scoring vs ground truth, AUC-vs-k curves, charts
│   └── cli.py          # featsel run
├── tests/              # 6 tests (recommended pipeline must drop all junk, keep ≥ 3 true drivers)
├── reports/            # metrics.json + figures
└── demo/               # demo video + script that renders it
```

**Tech:** Python, scikit-learn (L1 logistic, LogisticRegressionCV, permutation importance), XGBoost, pandas, NumPy, matplotlib, pytest, ruff, GitHub Actions.
