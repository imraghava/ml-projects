"""Perplexity by model order, and keyboard quality by suggestion source, on held-out documents."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .corpus import load  # noqa: E402
from .ngram import KneserNey  # noqa: E402
from .suggest import build_tables, simulate_typing, suggest  # noqa: E402

EXAMPLES = [
    ["you", "can"],
    ["declare", "the"],
    ["the", "request"],
    ["path", "operation"],
    ["pydantic", "model"],
    ["in", "the"],
]


def run(corpus: str | Path = "data/sentences.jsonl", out_dir: str | Path = "reports") -> dict:
    out = Path(out_dir)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    train, test = load(corpus, "train"), load(corpus, "test")

    ppl = {}
    for n in (1, 2, 3, 4):
        ppl[f"{n}-gram"] = round(KneserNey(n).fit(train).perplexity(test), 1)

    model = KneserNey(3).fit(train)
    tables = build_tables(model)
    variants = {
        "Most frequent words": {**tables, "tri": {}, "bi": {}},
        "Bigram (previous word)": {**tables, "tri": {}},
        "Trigram Kneser-Ney (2 words)": tables,
    }
    keyboard = {name: simulate_typing(t, model.vocab, test) for name, t in variants.items()}
    examples = {" ".join(ctx): suggest(tables, model.vocab, ctx, "", 3) for ctx in EXAMPLES}

    summary = {
        "corpus": {
            "train_sentences": len(train),
            "test_sentences": len(test),
            "train_tokens": sum(map(len, train)),
            "test_tokens": sum(map(len, test)),
            "vocab": len(model.vocab),
            "trigram_contexts": len(tables["tri"]),
            "bigram_contexts": len(tables["bi"]),
        },
        "perplexity": ppl,
        "keyboard": keyboard,
        "examples": examples,
    }
    (out / "metrics.json").write_text(json.dumps(summary, indent=2))
    plot(summary, out / "figures" / "results.png")
    return {"summary": summary, "model": model, "tables": tables}


def plot(s: dict, path: Path) -> None:
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4.2))
    names, vals = list(s["perplexity"]), list(s["perplexity"].values())
    bars = a1.bar(names, vals, color=["#8a8f98", "#93c5fd", "#2563eb", "#93c5fd"])
    for b, v in zip(bars, vals, strict=True):
        a1.text(b.get_x() + b.get_width() / 2, v + 6, f"{v:.0f}", ha="center", fontsize=9)
    a1.set_title("Perplexity on unseen documents (lower is better)", loc="left", fontweight="bold", fontsize=11)
    kb = s["keyboard"]
    names = list(kb)
    ksr = [kb[n]["keystroke_savings_pct"] for n in names]
    bars = a2.barh(names[::-1], ksr[::-1], color=["#2563eb", "#93c5fd", "#8a8f98"])
    for b, v in zip(bars, ksr[::-1], strict=True):
        a2.text(v + 0.8, b.get_y() + b.get_height() / 2, f"{v:.1f}%", va="center", fontsize=9)
    a2.set_xlim(0, max(ksr) * 1.2)
    a2.set_title("Keystrokes saved with 3 suggestions", loc="left", fontweight="bold", fontsize=11)
    for a in (a1, a2):
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
