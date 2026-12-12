"""Quality gate: CI fails if retrieval or the guardrail regress on the real evaluation set."""

from pathlib import Path

import pytest

from ragagent.evaluate import guardrail_metrics, load_questions, retrieval_metrics
from ragagent.ingest import load_corpus
from ragagent.retrieval import HybridRetriever, LSAEmbedder

ROOT = Path(__file__).parents[1]


@pytest.fixture(scope="module")
def real():
    retriever = HybridRetriever(load_corpus(ROOT / "data" / "corpus.jsonl"), LSAEmbedder())
    return retriever, load_questions(ROOT / "eval" / "questions.jsonl")


def test_hybrid_retrieval_quality(real):
    retriever, questions = real
    hybrid = retrieval_metrics(retriever, [q for q in questions if q["category"] == "in_scope"])["hybrid"]
    assert hybrid["hit@5"] >= 0.90
    assert hybrid["mrr@10"] >= 0.70


def test_guardrail_quality(real):
    g = guardrail_metrics(*real)
    assert g["cv_answerable_pass_rate"] >= 0.90
    assert g["cv_off_topic_refusal_rate"] >= 0.85
