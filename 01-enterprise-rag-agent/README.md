# Enterprise RAG Agent

**An AI assistant that answers questions from a company's documentation, cites every claim, and declines when the documents don't contain the answer.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![FAISS](https://img.shields.io/badge/vector%20search-FAISS-green) ![LLM](https://img.shields.io/badge/LLM-Azure%20OpenAI%20%7C%20OpenAI%20%7C%20Hugging%20Face-purple) ![tests](https://img.shields.io/badge/tests-28%20passing-brightgreen) [![Hugging Face Space](https://img.shields.io/badge/%F0%9F%A4%97%20Live%20demo-Hugging%20Face-yellow)](https://huggingface.co/spaces/imraghava/enterprise-rag-agent)

## 🎬 Demo

[![Demo: hybrid retrieval, cited answers, guardrail, evaluation](demo/demo.gif)](demo/demo.mp4)

▶️ **[Watch the video (MP4)](demo/demo.mp4)** · 🤗 **[Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/enterprise-rag-agent)** (runs entirely in your browser) · 📊 **[Evaluation dataset](https://huggingface.co/datasets/imraghava/fastapi-docs-rag-eval)**

---

## In one minute (for non-technical readers)

Companies hold knowledge in thousands of pages of internal documentation. Engineers waste time searching it, and a generic chatbot will confidently **make answers up**. That's unacceptable when people act on the answer.

This project is a document assistant built around three promises:

1. **It finds the right page.** For 96% of real questions, the page that answers the question is in its top 5 results.
2. **It shows its work.** Every answer links to the exact section of the documentation it came from.
3. **It says "I don't know."** Questions outside the documentation are refused *before* any AI model is called, which saves cost and prevents made-up answers. In testing, it refused 90% of off-topic and 100% of near-miss technical questions, while still answering 94.5% of the real ones.

The knowledge base here is the public FastAPI documentation (123 pages, MIT licence), standing in for an organisation's internal engineering docs. Point it at any folder of Markdown files to use your own.

| Answer with citations | Out-of-scope question, refused |
|---|---|
| ![Answer](docs/screenshot-answer.png) | ![Refusal](docs/screenshot-refusal.png) |

---

## Architecture

```mermaid
flowchart LR
    subgraph Ingestion
        A[Markdown docs<br/>123 pages] --> B[Clean + inline code examples]
        B --> C[Heading-aware chunking<br/>1,125 chunks + deep links]
    end
    subgraph Retrieval
        C --> D1[BM25<br/>keyword index]
        C --> D2[Embeddings<br/>FAISS vector index]
        D1 & D2 --> E[Reciprocal Rank Fusion]
    end
    Q[Question] --> E
    E --> G{Guardrail<br/>query coverage ≥ 0.48?}
    G -- no --> R[Refuse:<br/>no LLM call]
    G -- yes --> H[Agent<br/>LLM + search_docs tool]
    H -- follow-up search --> E
    H --> V[Citation check]
    V --> O[Answer + sources]
```

The same agent is served four ways: a **FastAPI REST API** (`POST /ask`), a **Gradio web app**, a **CLI**, and a **browser edition** (`web/`). The browser edition is a JavaScript port of the retrieval engine that runs entirely client-side, powers the free Hugging Face Space, and is tested against the Python engine.

## Evaluation

All numbers below come from `rag-agent eval` on a hand-written set of **55 real questions**, each labelled with the page(s) that answer it, plus **20 out-of-scope questions**: 10 off-topic and 10 "near-miss" technical questions about other frameworks such as Django, Spring and EF Core.

### Retrieval (page level)

| Retriever | Hit@1 | Hit@3 | Hit@5 | MRR@10 | p50 latency |
|---|---:|---:|---:|---:|---:|
| BM25 (keyword) | 0.64 | 0.87 | 0.94 | 0.76 | 5 ms |
| Dense (vector) | **0.66** | **0.94** | 0.94 | **0.80** | 5 ms |
| **Hybrid (RRF)**, the default | 0.62 | 0.93 | **0.96** | 0.77 | 5 ms |

![Retrieval quality](reports/figures/retrieval_quality.png)

**Reading this honestly:** hybrid search gives the best recall at 5, which is what matters most for RAG because the LLM sees the top 5 chunks. Pure dense search ranks the single best page first slightly more often. A cross-encoder reranker on top of hybrid recall is the natural next step to lift Hit@1.

> These figures use the offline LSA embedder (TF-IDF + SVD), so CI and tests run with no model download. The live Space uses the neural `all-MiniLM-L6-v2`; reproduce its numbers with `rag-agent eval --embedder minilm`.

### Out-of-scope guardrail

Similarity scores alone can't tell "shares a word with the docs" from "is answered by the docs." *Mount Everest* matches pages about **mount**ing sub-applications. The guardrail instead measures **query coverage**: the IDF-weighted share of the question's informative terms that actually appear in the top results. Terms the corpus has never seen count at full weight.

The threshold is tuned with **stratified 5-fold cross-validation**, so each rate below comes from questions the threshold was not tuned on:

| | Result |
|---|---:|
| Answerable questions let through | **94.5%** |
| Off-topic questions refused | **90%** |
| Near-miss technical questions refused | **100%** |

![Guardrail](reports/figures/guardrail.png)

Anything that passes the guardrail but still isn't covered is handled by the LLM. Its instructions require citations and a fixed refusal phrase, and answers with no valid citation are flagged as ungrounded.

### Answer grounding (no LLM, extractive mode)

Without an LLM, the agent answers 52 of 55 questions, and **74.5%** of those answers cite a page that actually answers the question, in a median of 4 ms. This is the guaranteed baseline. With an LLM, answers become fluent and multi-source, and the same citation check applies.

## Technical highlights

- **Heading-aware chunking:** splits on Markdown headings, never inside a code block, and keeps the heading path (`Lifespan Events › Use case`) plus a deep link with the anchor for every chunk. Code examples referenced by the docs are inlined, so answers can include real code.
- **Hybrid retrieval:** a BM25 implementation on sparse matrices, plus a FAISS inner-product index, fused with Reciprocal Rank Fusion. RRF avoids calibrating two incompatible score scales.
- **Agentic retrieval:** the LLM gets the top 5 chunks plus a `search_docs` tool, so a multi-part question like "return a 404 *and* deploy with Docker" triggers a second search. Every retrieved chunk gets a stable citation number for the whole turn, and invented citation numbers are dropped.
- **Provider-agnostic LLM layer:** Azure OpenAI, OpenAI and the Hugging Face Inference router share one OpenAI-compatible client, chosen from environment variables. If a model doesn't support tool calling, the agent falls back to single-pass answering.
- **Graceful degradation:** with no API key, it still returns cited extractive answers, so the demo never breaks.
- **Quality gate in CI:** `tests/test_quality_gate.py` runs the real evaluation and fails the build if Hit@5, MRR or the guardrail rates drop below their thresholds.
- **Browser edition with a parity test:** `web/engine.js` ports BM25, query coverage, RRF and extractive answering to JavaScript. Query embeddings come from MiniLM via transformers.js, and chunk embeddings are precomputed in CI. `tests/test_web_parity.py` runs the JS engine under Node on all 75 questions and requires agreement with Python. Results: same top result on 100% (keyword) and 96% (hybrid), the same refuse/answer decision on 100%, and identical answer text on 100%.

## Run it

```bash
cd 01-enterprise-rag-agent
pip install -e ".[dev,ui,neural]"

rag-agent ask "How do I return a 404 error?"     # terminal
python app.py                                     # web app on http://localhost:7860
rag-agent serve                                   # REST API, docs at http://localhost:8000/docs
rag-agent eval                                    # metrics + charts into reports/
pytest -q                                         # 28 tests: quality gate + JS/Python parity
rag-agent export-web && python -m http.server -d web   # browser edition on http://localhost:8000
```

**Turn on LLM answers** by setting one of these (Azure takes precedence):

| Provider | Environment variables |
|---|---|
| Azure OpenAI | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT` |
| OpenAI | `OPENAI_API_KEY`, optional `LLM_MODEL` (default `gpt-4o-mini`) |
| Hugging Face | `HF_TOKEN`, optional `LLM_MODEL` (default `Qwen/Qwen2.5-7B-Instruct`) |

**Use your own documents:** `rag-agent ingest /path/to/markdown --out data/corpus.jsonl`

## Deployment

Every push to `main` that touches this folder runs `.github/workflows/deploy-hf-space.yml`, which:

1. computes MiniLM embeddings for all 1,125 chunks on the CI runner,
2. publishes the browser edition as the free static Space **imraghava/enterprise-rag-agent**,
3. publishes the corpus and the labelled questions as the dataset **imraghava/fastapi-docs-rag-eval**.

It needs one repository secret, `HF_TOKEN`, a Hugging Face token with Write access. Hugging Face now requires a paid plan for Gradio and Docker Spaces, so the free Space runs client-side. The Gradio app (`app.py`, card in `hf/space-gradio-README.md`) deploys unchanged on a paid plan or any Python host.

## Project structure

```
01-enterprise-rag-agent/
├── app.py                    # Gradio UI (local, or a paid Hugging Face Space)
├── web/                      # browser edition: engine.js (JS port), app.js, index.html
├── hf/                       # Hugging Face Space and dataset cards
├── src/ragagent/
│   ├── ingest.py             # Markdown cleaning, code inlining, heading-aware chunking
│   ├── retrieval.py          # BM25, embedders, FAISS index, RRF fusion, query coverage
│   ├── agent.py              # guardrail, tool-calling agent, extractive fallback, citations
│   ├── llm.py                # Azure OpenAI / OpenAI / Hugging Face providers
│   ├── evaluate.py           # retrieval metrics, CV-tuned guardrail, grounding
│   ├── api.py                # FastAPI REST service
│   ├── export_web.py         # index + embeddings export for the browser edition
│   └── cli.py                # rag-agent ingest | eval | ask | serve
├── data/corpus.jsonl         # 1,125 chunks (FastAPI docs, MIT)
├── eval/questions.jsonl      # 75 labelled evaluation questions
├── tests/                    # 28 tests: unit, agent loop with a scripted LLM, API, quality gate, JS parity
└── reports/                  # metrics.json + charts
```

## Limitations and next steps

- The evaluation set is small (75 questions). Rates such as "100% of near-miss refused" have wide confidence intervals; the next step is growing it with user questions from logs.
- End-to-end answer quality *with* an LLM (faithfulness, completeness) isn't measured here yet. The plan is an LLM-as-judge evaluation with a human-labelled sample to check the judge.
- Next improvements: a cross-encoder reranker for Hit@1, per-user access control on chunks (document-level permissions), and streaming responses.
