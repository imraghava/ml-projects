---
title: Enterprise RAG Agent
emoji: 📚
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.33.0
app_file: app.py
pinned: true
license: mit
short_description: Cited answers over engineering docs, with a guardrail
---

# Enterprise RAG Agent

Ask questions about engineering documentation (the FastAPI docs, 123 pages). Every answer
**cites its sources**, or the agent **declines** when the docs don't cover the question.

- Hybrid retrieval: BM25 + MiniLM embeddings (FAISS), fused with Reciprocal Rank Fusion
- Tool-calling agent that can run follow-up searches for multi-part questions
- Out-of-scope guardrail tuned with cross-validation
- Works with Azure OpenAI, OpenAI or the Hugging Face Inference router; falls back to
  cited extractive answers when no key is set

**Enable LLM answers:** add a Space secret `HF_TOKEN` (or `OPENAI_API_KEY`, or the
`AZURE_OPENAI_*` variables). Optional: `LLM_MODEL` to choose the model.

Source code, evaluation and tests: https://github.com/imraghava/ml-projects/tree/main/11-enterprise-rag-agent
