---
title: Enterprise RAG Agent
emoji: 📚
colorFrom: blue
colorTo: indigo
sdk: static
pinned: true
license: mit
short_description: Cited answers over engineering docs, with a guardrail
tags:
  - rag
  - retrieval
  - bm25
  - sentence-transformers
  - transformers.js
---

# Enterprise RAG Agent (browser edition)

Ask questions about engineering documentation (the FastAPI docs, 123 pages). Every answer
**cites its sources**, or the agent **declines** when the docs don't cover the question.

Everything runs **in your browser**: BM25 keyword search, MiniLM vector search
(transformers.js) fused with Reciprocal Rank Fusion, a query-coverage guardrail, and
cited extractive answers. The JavaScript engine is a line-for-line port of the Python
package and is tested against it: same top result on 100% (keyword) and 96% (hybrid)
of the evaluation questions, and identical answers.

| Metric (75 labelled questions) | Result |
|---|---:|
| Answer page in top 5 (hybrid) | 96% |
| Answerable questions answered | 94.5% |
| Out-of-scope questions refused (CV) | 90–100% |

The full Python version adds a tool-calling LLM agent (Azure OpenAI, OpenAI or
Hugging Face), a FastAPI REST API, evaluation and 28 tests:
https://github.com/imraghava/ml-projects/tree/main/11-enterprise-rag-agent

Evaluation data: https://huggingface.co/datasets/imraghava/fastapi-docs-rag-eval
