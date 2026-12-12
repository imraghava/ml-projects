"""Builds the agent once and shares it between the web UI, the REST API and the CLI."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from .agent import RagAgent
from .ingest import load_corpus
from .llm import llm_from_env
from .retrieval import HybridRetriever, make_embedder

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CORPUS = PROJECT_ROOT / "data" / "corpus.jsonl"


@lru_cache(maxsize=1)
def get_agent(corpus: str | None = None, embedder: str | None = None) -> RagAgent:
    chunks = load_corpus(corpus or os.environ.get("RAG_CORPUS", DEFAULT_CORPUS))
    retriever = HybridRetriever(chunks, make_embedder(embedder or os.environ.get("RAG_EMBEDDER", "auto")))
    return RagAgent(retriever, llm_from_env())
