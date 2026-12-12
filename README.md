# Applied Machine Learning Projects

Production-minded ML projects by **Raghava Mahankali**, an AI Engineer and Lead Full Stack .NET Developer with 12+ years building enterprise systems for government and Fortune 500 organisations.

Each project is a self-contained, tested Python package with a plain-language summary at the top of its README, followed by the technical depth: modelling choices, evaluation, and trade-offs.

## Featured: Smart Loan Recovery System

[![Smart Loan Recovery demo](03-smart-loan-recovery/demo/demo.gif)](03-smart-loan-recovery)

A default-risk model plus a cost-aware decision engine that recovers **43.6% more net value** than rule-based collections. [Read the project →](03-smart-loan-recovery) · [Watch the demo video](03-smart-loan-recovery/demo/demo.mp4)

## Projects

| # | Project | What it shows | Status |
|---|---------|---------------|--------|
| 03 | [Smart Loan Recovery System](03-smart-loan-recovery) | Default-risk model + cost-aware decision engine: **+43.6% net recovery vs. rule-based collections** | ✅ Complete |
| 01 | Feature selection at scale | L1, variance and importance-based selection on 500+ columns | 🔜 Planned |
| 04 | Stacked ensemble | XGBoost + linear meta-learner as a challenger to project 03 | 🔜 Planned |
| 08 | Packaging ML code | Installable wheel, config, tests, reproducibility | 🔜 Planned |
| 06 | Model serving | FastAPI + Docker for the loan-recovery model | 🔜 Planned |
| 07 | MLOps pipeline | Airflow DAG for scheduled retraining and evaluation | 🔜 Planned |
| 02 | Geospatial clustering | DBSCAN with Haversine distance | 🔜 Planned |
| 05 | Predictive keyboard | n-gram language model for next-word prediction | 🔜 Planned |
| 09 | RAG from scratch | Chunking, embeddings, FAISS, LLM answer generation | 🔜 Planned |
| 10 | LLM fine-tuning | LoRA on a small open-source model | 🔜 Planned |

Projects 01, 04, 08, 06 and 07 build on the project 03 model, so together they form one end-to-end ML system: **data → model → package → API → automated retraining**.

## Engineering standards across the repo

- Reproducible runs (fixed seeds, configuration files, pinned minimum versions)
- sklearn `Pipeline`s end to end, so there is no training/serving skew
- Unit and smoke tests, plus linting with `ruff`, run in GitHub Actions on every push
- Honest evaluation: held-out test set used once, with baselines and limitations stated
