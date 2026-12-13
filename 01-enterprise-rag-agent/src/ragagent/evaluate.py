"""Offline evaluation: retrieval quality, guardrail accuracy and answer grounding.

* Retrieval: Hit@k and MRR@10 at page level for BM25, dense and hybrid search.
* Guardrail: thresholds tuned with stratified 5-fold cross-validation, so the
  reported refusal rates come from questions the thresholds were not tuned on.
* Answers: share of in-scope answers that cite a page that actually answers the question.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from sklearn.model_selection import StratifiedKFold  # noqa: E402

from .agent import RagAgent  # noqa: E402
from .retrieval import HybridRetriever  # noqa: E402

KS = (1, 3, 5)
COLORS = {"bm25": "#8a8f98", "dense": "#93c5fd", "hybrid": "#2563eb"}
LABELS = {"bm25": "BM25 (keyword)", "dense": "Dense (vector)", "hybrid": "Hybrid (RRF)"}


def load_questions(path: str | Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def ranked_pages(retriever: HybridRetriever, question: str, mode: str, depth: int = 30) -> list[str]:
    pages: list[str] = []
    for hit in retriever.search(question, depth, mode).hits:
        if hit.chunk.page not in pages:
            pages.append(hit.chunk.page)
    return pages


def retrieval_metrics(retriever: HybridRetriever, questions: list[dict]) -> dict:
    out = {}
    for mode in HybridRetriever.MODES:
        hits = {k: [] for k in KS}
        rr, latency = [], []
        for q in questions:
            t = time.perf_counter()
            pages = ranked_pages(retriever, q["question"], mode)
            latency.append((time.perf_counter() - t) * 1000)
            rank = next((i for i, p in enumerate(pages) if p in q["gold_pages"]), None)
            for k in KS:
                hits[k].append(rank is not None and rank < k)
            rr.append(1 / (rank + 1) if rank is not None and rank < 10 else 0.0)
        out[mode] = {
            **{f"hit@{k}": round(float(np.mean(v)), 3) for k, v in hits.items()},
            "mrr@10": round(float(np.mean(rr)), 3),
            "p50_latency_ms": round(float(np.median(latency)), 1),
        }
    return out


def fit_threshold(scores: np.ndarray, y: np.ndarray, min_recall: float = 0.95) -> float:
    """Highest threshold that still lets >= min_recall of answerable questions through."""
    pos = np.sort(scores[y == 1])
    return float(pos[int(np.floor((1 - min_recall) * len(pos)))]) if len(pos) else 0.0


def guardrail_metrics(retriever: HybridRetriever, questions: list[dict], seed: int = 0) -> dict:
    cov = np.array([retriever.search(q["question"], 5, "hybrid").coverage for q in questions])
    y = np.array([q["category"] == "in_scope" for q in questions], dtype=int)
    cat = np.array([q["category"] for q in questions])

    passed = np.zeros(len(y), dtype=bool)
    for train, test in StratifiedKFold(5, shuffle=True, random_state=seed).split(cov, y):
        passed[test] = cov[test] >= fit_threshold(cov[train], y[train])
    return {
        "cv_answerable_pass_rate": round(float(passed[y == 1].mean()), 3),
        "cv_off_topic_refusal_rate": round(float((~passed[cat == "off_topic"]).mean()), 3),
        "cv_near_miss_refusal_rate": round(float((~passed[cat == "near_miss"]).mean()), 3),
        "min_coverage": round(fit_threshold(cov, y), 3),
        "_points": {"coverage": cov.tolist(), "category": cat.tolist()},
    }


def answer_metrics(agent: RagAgent, questions: list[dict]) -> dict:
    in_scope = [q for q in questions if q["category"] == "in_scope"]
    correct, answered, latency = 0, 0, []
    for q in in_scope:
        ans = agent.answer(q["question"])
        latency.append(ans.latency_ms)
        if not ans.refused:
            answered += 1
            correct += any(s.chunk.page in q["gold_pages"] for s in ans.cited_sources)
    return {
        "engine": agent.engine,
        "answered": answered,
        "of": len(in_scope),
        "cites_correct_page": round(correct / len(in_scope), 3),
        "p50_latency_ms": round(float(np.median(latency)), 1),
    }


def plot_retrieval(metrics: dict, path: Path) -> None:
    names = [f"hit@{k}" for k in KS] + ["mrr@10"]
    x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(7.5, 4.2))
    for i, mode in enumerate(HybridRetriever.MODES):
        vals = [metrics[mode][n] for n in names]
        bars = ax.bar(x + (i - 1) * 0.26, vals, 0.25, color=COLORS[mode], label=LABELS[mode])
        for b, v in zip(bars, vals, strict=True):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.2f}", ha="center", fontsize=8)
    ax.set_xticks(x, ["Hit@1", "Hit@3", "Hit@5", "MRR@10"])
    ax.set_ylim(0, 1.08)
    ax.set_title("Retrieval quality on 55 real questions (page level)", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, ncols=3, loc="upper left", bbox_to_anchor=(0, -0.08))
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_guardrail(g: dict, path: Path) -> None:
    p = g["_points"]
    style = [
        ("in_scope", "#2563eb", "Answerable (55)"),
        ("near_miss", "#f59e0b", "Near-miss tech (10)"),
        ("off_topic", "#ef4444", "Off-topic (10)"),
    ]
    rng = np.random.default_rng(0)
    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    for row, (cat, col, _label) in enumerate(style):
        vals = [v for v, c in zip(p["coverage"], p["category"], strict=True) if c == cat]
        ax.scatter(
            vals, row + rng.uniform(-0.18, 0.18, len(vals)), c=col, s=36, alpha=0.85, edgecolors="white", linewidths=0.5
        )
    ax.axvline(g["min_coverage"], color="#111827", ls="--", lw=1.2)
    ax.text(g["min_coverage"] + 0.012, 1.5, f"threshold {g['min_coverage']:.2f}\n(tuned by 5-fold CV)", fontsize=9)
    ax.set_yticks(range(3), [s[2] for s in style])
    ax.set_xlim(-0.03, 1.03)
    ax.set_xlabel("Query coverage: share of the question's informative terms found in the top results")
    ax.set_title("Out-of-scope guardrail: refuse left of the line", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def run(retriever: HybridRetriever, questions_path: str | Path, out_dir: str | Path, agent: RagAgent) -> dict:
    out = Path(out_dir)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    questions = load_questions(questions_path)
    in_scope = [q for q in questions if q["category"] == "in_scope"]

    retrieval = retrieval_metrics(retriever, in_scope)
    guardrail = guardrail_metrics(retriever, questions)
    agent.min_coverage = guardrail["min_coverage"]
    answers = answer_metrics(agent, questions)

    plot_retrieval(retrieval, out / "figures" / "retrieval_quality.png")
    plot_guardrail(guardrail, out / "figures" / "guardrail.png")
    summary = {
        "corpus": {
            "chunks": len(retriever.chunks),
            "pages": len({c.page for c in retriever.chunks}),
            "embedder": retriever.embedder.name,
        },
        "questions": {
            "in_scope": len(in_scope),
            "off_topic": sum(q["category"] == "off_topic" for q in questions),
            "near_miss": sum(q["category"] == "near_miss" for q in questions),
        },
        "retrieval": retrieval,
        "guardrail": {k: v for k, v in guardrail.items() if not k.startswith("_")},
        "answers": answers,
    }
    (out / "metrics.json").write_text(json.dumps(summary, indent=2))
    return summary
