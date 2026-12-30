# Applied Machine Learning Projects

Production-minded ML projects by **Raghava Mahankali**, an AI Engineer and Lead Full Stack .NET Developer with 12+ years building enterprise systems for government and Fortune 500 organisations.

Each project is a self-contained, tested Python package with a plain-language summary at the top of its README, followed by the technical depth: modelling choices, evaluation, and trade-offs.

## Featured: Enterprise RAG Agent 🤗

[![Enterprise RAG Agent demo](01-enterprise-rag-agent/demo/demo.gif)](01-enterprise-rag-agent)

An AI assistant that answers from company documentation, **cites every claim**, and **declines** when the docs don't cover the question. Hybrid BM25 + FAISS retrieval finds the right page in the top 5 for **96%** of real questions, and a cross-validated guardrail refuses **90–100%** of out-of-scope questions before any LLM call. It works with Azure OpenAI, OpenAI or Hugging Face models.
[Read the project →](01-enterprise-rag-agent) · [Live demo on Hugging Face](https://huggingface.co/spaces/imraghava/enterprise-rag-agent) · [Watch the video](01-enterprise-rag-agent/demo/demo.mp4)

## Featured: Smart Loan Recovery System

[![Smart Loan Recovery demo](03-smart-loan-recovery/demo/demo.gif)](03-smart-loan-recovery)

A default-risk model plus a cost-aware decision engine that recovers **43.6% more net value** than rule-based collections. [Read the project →](03-smart-loan-recovery) · [Watch the demo video](03-smart-loan-recovery/demo/demo.mp4)

## Projects

| # | Project | What it shows | Status |
|---|---------|---------------|--------|
| 01 | [Enterprise RAG Agent](01-enterprise-rag-agent) 🤗 | Hybrid retrieval, tool-calling agent, cited answers, CV-tuned guardrail, live on Hugging Face | ✅ Complete |
| 02 | [LoRA fine-tuning](02-lora-finetuning) 🤗 | SmolLM2-135M + LoRA turns free-text loan notes into strict JSON: field accuracy 8.8% → 84.5% on unseen writing styles, trained on CPU in GitHub Actions; adapter on the Hugging Face Hub | ✅ Complete |
| 03 | [Smart Loan Recovery System](03-smart-loan-recovery) | Default-risk model + cost-aware decision engine: **+43.6% net recovery vs. rule-based collections** | ✅ Complete |
| 04 | [Feature selection at scale](04-feature-selection) | 536 → 6 columns, zero junk kept, AUC 0.813 → 0.853, graded against known ground truth | ✅ Complete |
| 05 | [Stacked ensemble challenger](05-stacked-ensemble) | Champion/challenger with a corrected t-test and dollar check: keeps the champion on linear data, promotes the stack (+$60K) on non-linear data | ✅ Complete |
| 06 | [Loan Risk API: packaging + serving](06-model-serving) | Versioned model bundle with SHA-256 integrity check, FastAPI + Pydantic validation, multi-stage non-root Docker image, CI smoke test + benchmark, published to GHCR | ✅ Complete |
| 07 | [Drift-aware retraining (Airflow)](07-airflow-retraining) | Airflow 3 DAG: validate → monitor drift + calibration → retrain → promote on evidence; +$901K vs a frozen model in a simulated shock | ✅ Complete |
| 08 | [Geospatial clustering](08-geospatial-clustering) 🤗 | 3,375 US airports: k-means on the sphere + DBSCAN haversine; flat degrees get 24% of Alaskan nearest neighbours wrong; live map on Hugging Face | ✅ Complete |
| 09 | [Predictive keyboard](09-predictive-keyboard) 🤗 | From-scratch Kneser-Ney model on developer docs: 51.9% keystrokes saved on unseen documents; live typing demo on Hugging Face | ✅ Complete |
| 10 | [Stranger Chat (C# + ML.NET)](10-stranger-chat) 🤗 | Real-time chat between two random people (ASP.NET Core SignalR); an ML.NET model blocks abuse and scams before delivery: 93.2% correct on held-out data, 0 of 50 friendly chat messages blocked; [live on Hugging Face](https://huggingface.co/spaces/imraghava/stranger-chat) | ✅ Complete |
| 11 | [JobPilot job tracker (C# + ML.NET)](11-job-tracker) 🤗 | A free job application board for anyone; an ML.NET model trained on 71K U.S. Dept. of Labor O*NET rows classifies postings into 22 job families (46 of 47 right) and finds the exact occupation, pay, skills and resume match; [live on Hugging Face](https://huggingface.co/spaces/imraghava/job-tracker) | ✅ Complete |
| 12 | [Trust Arena (TypeScript + AI)](12-trust-arena) 🤗 | Game theory you can play: the trust game vs 8 classic strategies, Axelrod's tournament, evolution over 200 generations, a Bayesian detector of your strategy and a Q-learning AI that learns when trust pays; [live on Hugging Face](https://huggingface.co/spaces/imraghava/trust-arena) | ✅ Complete |
| 13 | [Salary Negotiation Simulator (Python + Pyodide)](13-salary-negotiation) 🤗 | Practise asking for a raise against an AI boss with a hidden limit; a Bayesian coach reads the boss from offers and wording and gets **98.0%** of the limit in 1,000 simulated negotiations vs 92.3% for "ask for 10% more"; pure Python running in the browser, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/salary-negotiation) | ✅ Complete |
| 14 | [Hindu Calendar / Panchang (Java + TeaVM)](14-hindu-calendar) 🪔 | Tithi, nakshatra, yoga, karana, lunar month and festivals for 17 cities; Java compiled to JavaScript; a least-squares model learned the Moon's orbit to **0.14′** on 25 unseen years; festival dates match a published calendar on **23 of 25** in a held-out year; [live on Hugging Face](https://huggingface.co/spaces/imraghava/hindu-calendar) | ✅ Complete |
| 15 | [Resolution Keeper (Kotlin/JS)](15-resolution-keeper) 🎯 | A New Year habit tracker with the game between today-you and future-you (present bias, commitment devices); a from-scratch logistic regression on streaks predicts which habits last to week 10: AUC **0.896** from 3 weeks of check-ins vs 0.880 for counting days done, on held-out simulated people; Kotlin compiled to JavaScript, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/resolution-keeper) | ✅ Complete |
| 16 | [Interview Answer Coach (C# + Blazor WebAssembly)](16-interview-coach) 🎤 | Paste a "tell me about a time" answer and get each sentence labelled Situation, Task, Action or Result, a STAR score and tips; a from-scratch softmax regression with Viterbi decoding gets **91.4%** of sentences right on 30 hand-written held-out answers vs 75.3% for keyword rules (trained only on synthetic answers); C# running in the browser, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/interview-coach) | ✅ Complete |
| 17 | [Gift Finder (Dart + Flutter Web)](17-gift-finder) 🎁 | Five quick questions and a learned content-based recommender picks the gifts, with the reasons; a from-scratch logistic regression on 345 answer-by-gift features gets **71.7%** precision@5 on 2,000 held-out simulated people vs 62.6% for hand-written tag rules, and still ranks gifts it never saw in training; Dart running in the browser with Flutter, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/gift-finder) | ✅ Complete |
| 18 | [Secret Santa Matcher (R + webR)](18-secret-santa) 🎅 | Fair Secret Santa draws with couples, households and last year's pairs: exact counting by subset DP, uniform sampling, Hall's theorem for impossible rules; a paper hat is off by **10.2** points on average vs 2.0 (noise) for the app; a regression trained in R estimates the count for big groups to **0.03 bits** on groups bigger than any it trained on vs 0.05 for the best rule of thumb; base R running in the browser with webR, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/secret-santa) | ✅ Complete |
| 19 | [Story Spinner (Ruby + ruby.wasm)](19-story-spinner) 📜 | Stories in the style of five classic authors, written word by word by a from-scratch 4-gram Kneser-Ney language model trained on ten public-domain books; held-out perplexity **156** vs 495 for word frequency and 2,281 for a textbook add-one bigram; the same models name the author of 100-token test passages **92.2%** of the time (vs 90.6% for word counts); Ruby running in the browser with ruby.wasm, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/story-spinner) | ✅ Complete |
| 20 | [Price War Simulator (PHP + php-wasm)](20-price-war) 🏷️ | Two AI shops learn their prices with Q-learning written from scratch in PHP (the AER 2020 algorithmic-collusion experiment): on 100 held-out runs they reach **86.5%** of monopoly profit vs 10.2% for best-response bots, and the undercut test shows why: **81%** punish a one-round price cut, while memoryless learners price high with no punishment at all; PHP running in the browser with php-wasm, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/price-war) | ✅ Complete |
| 21 | [Connect Four vs AI (Lua + Fengari)](21-connect-four) 🔴 | Play Connect Four against minimax with alpha-beta pruning and a learned evaluation: a from-scratch logistic regression on 13 board features (including odd/even-row threats), trained on 70,151 self-play positions, beats a popular hand-written evaluation at the same search depth from depth 2 to 6 (up to **68.0%** of the points on 100 held-out openings; it loses at depth 1), and centre-first pruning cuts a 6-move search from 88,775 positions to 2,312; plain Lua running in the browser with Fengari, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/connect-four) | ✅ Complete |
| 24 | [Tragedy of the Commons (Scala + Scala.js)](24-tragedy-commons) 🎣 | Five independent Q-learning fishers share a simulated lake (game theory: the tragedy of the commons); with no rules they empty **37%** of 200 held-out lakes and myopic fishers empty all of them; a rule finder trains fishers under 23 settings of quotas, taxes, inspections with fines and closed seasons, chooses on validation lakes, and its pick, a **20% catch quota**, stops every collapse and earns **3.4×** the money; plain Scala running in the browser with Scala.js, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/tragedy-commons) | ✅ Complete |
| 25 | [Middle Ground (Python + Gradio + open LLM)](25-middle-ground) ⚖️ | Two sides, one calm look, for the MidwayThoughts blog: readers lean on disagreements told from both sides, and Qwen2.5-7B writes a middle-ground read that a checker keeps free of verdicts and labels; names and contact details scrubbed, crisis and harm stories kept back with help lines, every story moderated, data in a private dataset; [live on Hugging Face](https://huggingface.co/spaces/imraghava/middle-ground) | ✅ Complete |
| 26 | [City Route Planner (C++ + WebAssembly)](26-route-planner) 🗺️ | Dijkstra, A* and a learned A* heuristic race across 35,172 real Chicago intersections (City of Chicago street centerlines); a least-squares guess of the time left, trained on 40,000 exact travel times, explores **17.5%** of what Dijkstra explores on 1,000 held-out trips vs 47.9% for textbook A*, at 0.86% extra drive time, while exact A* with landmarks explores 9.2%; C++ running in the browser with Emscripten, installable on your phone; [live on Hugging Face](https://huggingface.co/spaces/imraghava/route-planner) | ✅ Complete |

🤗 = also published on [Hugging Face](https://huggingface.co/imraghava).

Daily LeetCode practice (NeetCode 150, in each day's language): [leetcode/](leetcode).

Projects 03 to 07 form one end-to-end ML system around the same loan model: **data → model → feature selection → challenger → package + API → automated retraining**.

## Engineering standards across the repo

- Reproducible runs (fixed seeds, configuration files, pinned minimum versions)
- sklearn `Pipeline`s end to end, so there is no training/serving skew
- Unit and smoke tests, plus linting with `ruff`, run in GitHub Actions on every push
- Honest evaluation: held-out test set used once, with baselines and limitations stated
