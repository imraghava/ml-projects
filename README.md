# Applied Machine Learning Projects

Production-minded ML projects by **Raghava Mahankali**, an AI Engineer and Lead Full Stack .NET Developer with 12+ years building enterprise systems for government and Fortune 500 organisations.

Each project is a self-contained, tested Python package with a plain-language summary at the top of its README, followed by the technical depth: modelling choices, evaluation, and trade-offs.

## Featured: Enterprise RAG Agent 🤗

[![Enterprise RAG Agent demo](11-enterprise-rag-agent/demo/demo.gif)](11-enterprise-rag-agent)

An AI assistant that answers from company documentation, **cites every claim**, and **declines** when the docs don't cover the question. Hybrid BM25 + FAISS retrieval finds the right page in the top 5 for **96%** of real questions, and a cross-validated guardrail refuses **90–100%** of out-of-scope questions before any LLM call. It works with Azure OpenAI, OpenAI or Hugging Face models.
[Read the project →](11-enterprise-rag-agent) · [Live demo on Hugging Face](https://huggingface.co/spaces/imraghava/enterprise-rag-agent) · [Watch the video](11-enterprise-rag-agent/demo/demo.mp4)

## Featured: Smart Loan Recovery System

[![Smart Loan Recovery demo](03-smart-loan-recovery/demo/demo.gif)](03-smart-loan-recovery)

A default-risk model plus a cost-aware decision engine that recovers **43.6% more net value** than rule-based collections. [Read the project →](03-smart-loan-recovery) · [Watch the demo video](03-smart-loan-recovery/demo/demo.mp4)

## Projects

| # | Project | What it shows | Status |
|---|---------|---------------|--------|
| 11 | [Enterprise RAG Agent](11-enterprise-rag-agent) | Hybrid retrieval, tool-calling agent, cited answers, CV-tuned guardrail, live on Hugging Face | ✅ Complete |
| 03 | [Smart Loan Recovery System](03-smart-loan-recovery) | Default-risk model + cost-aware decision engine: **+43.6% net recovery vs. rule-based collections** | ✅ Complete |
| 01 | [Feature selection at scale](01-feature-selection) | 536 → 6 columns, zero junk kept, AUC 0.813 → 0.853, graded against known ground truth | ✅ Complete |
| 04 | [Stacked ensemble challenger](04-stacked-ensemble) | Champion/challenger with a corrected t-test and dollar check: keeps the champion on linear data, promotes the stack (+$60K) on non-linear data | ✅ Complete |
| 08 | [Packaging ML models](06-model-serving#project-08-packaging-the-model) | Wheelhouse builds, versioned model bundle with SHA-256 integrity check, metadata and schema | ✅ Complete (with 06) |
| 06 | [Loan Risk API](06-model-serving) | FastAPI + Pydantic validation, multi-stage non-root Docker image, CI smoke test + benchmark, published to GHCR | ✅ Complete |
| 07 | [Drift-aware retraining (Airflow)](07-airflow-retraining) | Airflow 3 DAG: validate → monitor drift + calibration → retrain → promote on evidence; +$901K vs a frozen model in a simulated shock | ✅ Complete |
| 02 | [Geospatial clustering](02-geospatial-clustering) 🤗 | 3,375 US airports: k-means on the sphere + DBSCAN haversine; flat degrees get 24% of Alaskan nearest neighbours wrong; live map on Hugging Face | ✅ Complete |
| 05 | [Predictive keyboard](05-predictive-keyboard) 🤗 | From-scratch Kneser-Ney model on developer docs: 51.9% keystrokes saved on unseen documents; live typing demo on Hugging Face | ✅ Complete |
| 09 | RAG from scratch | Covered and extended by project 11 | ✅ See 11 |
| 10 | [LoRA fine-tuning](10-lora-finetuning) 🤗 | SmolLM2-135M + LoRA turns free-text loan notes into strict JSON; trained and evaluated on CPU in GitHub Actions against zero-/one-shot baselines on held-out writing styles; adapter on the Hugging Face Hub | ✅ Complete |

Projects 01, 04, 08, 06 and 07 build on the project 03 model, so together they form one end-to-end ML system: **data → model → package → API → automated retraining**.

## Engineering standards across the repo

- Reproducible runs (fixed seeds, configuration files, pinned minimum versions)
- sklearn `Pipeline`s end to end, so there is no training/serving skew
- Unit and smoke tests, plus linting with `ruff`, run in GitHub Actions on every push
- Honest evaluation: held-out test set used once, with baselines and limitations stated
