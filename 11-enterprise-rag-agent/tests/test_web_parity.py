"""The browser engine (web/engine.js) must match the Python engine on the real evaluation set.

Runs the JavaScript under Node.js; skipped when Node is not installed.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from ragagent.agent import RagAgent
from ragagent.evaluate import load_questions
from ragagent.export_web import EMBED_FILE, export
from ragagent.ingest import load_corpus
from ragagent.retrieval import HybridRetriever, LSAEmbedder

ROOT = Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")


@pytest.fixture(scope="module")
def parity(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("web")
    chunks = load_corpus(ROOT / "data" / "corpus.jsonl")
    retriever = HybridRetriever(chunks, LSAEmbedder())
    agent = RagAgent(retriever, mode="bm25")
    questions = [q["question"] for q in load_questions(ROOT / "eval" / "questions.jsonl")]

    export(chunks, tmp, embeddings=retriever.index.vectors, model_id="lsa-256", min_coverage=agent.min_coverage)
    qvecs = retriever.embedder.encode(questions).tolist()
    (tmp / "q.json").write_text(json.dumps(questions))
    (tmp / "qv.json").write_text(json.dumps(qvecs))
    run = subprocess.run(
        [
            "node",
            str(ROOT / "tests" / "web_parity.mjs"),
            str(tmp / "index.json"),
            str(tmp / "q.json"),
            str(tmp / EMBED_FILE),
            str(tmp / "qv.json"),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return retriever, agent, questions, json.loads(run.stdout)


def _agreement(py_lists, js_lists, k):
    top1 = sum(p[:1] == j[:1] for p, j in zip(py_lists, js_lists, strict=True)) / len(py_lists)
    overlap = sum(len(set(p[:k]) & set(j[:k])) / k for p, j in zip(py_lists, js_lists, strict=True)) / len(py_lists)
    return top1, overlap


def test_bm25_rankings_match(parity):
    retriever, _, questions, js = parity
    py = [[h.chunk.id for h in retriever.search(q, 5, "bm25").hits] for q in questions]
    top1, overlap = _agreement(py, [r["bm25_ids"] for r in js], 5)
    # Remaining differences are exact score ties at rank 5 (float32 vs float64 arithmetic).
    assert top1 >= 0.97 and overlap >= 0.95, (top1, overlap)


def test_hybrid_rankings_match(parity):
    retriever, _, questions, js = parity
    py = [[h.chunk.id for h in retriever.search(q, 5, "hybrid").hits] for q in questions]
    top1, overlap = _agreement(py, [r["hybrid_ids"] for r in js], 5)
    assert top1 >= 0.95 and overlap >= 0.95, (top1, overlap)


def test_guardrail_and_answers_match(parity):
    _, agent, questions, js = parity
    answers = [agent.answer(q) for q in questions]
    refusals = sum(a.refused == r["refused"] for a, r in zip(answers, js, strict=True)) / len(questions)
    same_text = sum(a.text == r["text"] for a, r in zip(answers, js, strict=True)) / len(questions)
    assert refusals >= 0.97, refusals
    assert same_text >= 0.90, same_text
