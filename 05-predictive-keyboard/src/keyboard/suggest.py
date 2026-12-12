"""Keyboard suggestion engine: pruned top-k tables built from the Kneser-Ney model.

The browser can't afford the full model on every keystroke, so for each seen context we
precompute the top words *ranked by the full KN probability*, then back off:

    trigram context (u, v)  →  bigram context v  →  global top words  →  any vocab word (by frequency)

filtering by the letters typed so far. web/engine.js implements exactly this lookup and
tests/test_parity.py checks both produce identical suggestions.
"""

from __future__ import annotations

from .ngram import BOS, EOS, UNK, KneserNey

TOP_K = 8


def build_tables(model: KneserNey, top_k: int = TOP_K, min_ctx_count: int = 2) -> dict:
    assert model.n == 3, "tables are built from a trigram model"
    uni_rank = sorted((w for w in model.vocab if w not in (UNK, EOS)), key=lambda w: (-model.counts[1].get((w,), 0), w))
    top_uni = uni_rank[:40]

    bi = {}
    for (v,), followers in model.followers[2].items():
        if v in (UNK,) or model.ctx_total[2][(v,)] < min_ctx_count:
            continue
        cands = set(followers) | set(top_uni)
        cands -= {UNK, EOS}
        bi[v] = [w for w, _ in model.rank((v,), sorted(cands), top_k, order=2)]

    tri = {}
    for (u, v), followers in model.followers[3].items():
        if UNK in (u, v) or model.ctx_total[3][(u, v)] < min_ctx_count:
            continue
        cands = (set(followers) | set(bi.get(v, [])) | set(top_uni[:20])) - {UNK, EOS}
        tri[f"{u} {v}"] = [w for w, _ in model.rank((u, v), sorted(cands), top_k)]

    freq = sorted((w for w in model.vocab if w not in (UNK, EOS)), key=lambda w: (-model.unigram_freq[w], w))
    return {"tri": tri, "bi": bi, "uni": top_uni[: top_k * 2], "vocab_by_freq": freq}


def suggest(tables: dict, vocab: set[str], context: list[str], prefix: str = "", k: int = 3) -> list[str]:
    """Top-k next words given the previous words and the letters typed so far."""
    ctx = [w if w in vocab else UNK for w in context[-2:]]
    ctx = [BOS] * (2 - len(ctx)) + ctx
    lists = [
        tables["tri"].get(f"{ctx[0]} {ctx[1]}", []),
        tables["bi"].get(ctx[1], []),
        tables["uni"],
        tables["vocab_by_freq"] if prefix else [],
    ]
    out: list[str] = []
    for lst in lists:
        for w in lst:
            if w.startswith(prefix) and w not in out:
                out.append(w)
                if len(out) == k:
                    return out
    return out


def simulate_typing(tables: dict, vocab: set[str], sentences: list[list[str]], k: int = 3) -> dict:
    """Keystrokes needed when the user taps a suggestion as soon as the intended word appears.

    Baseline: every letter plus a space. Tapping a suggestion costs 1 and inserts the space.
    """
    typed = baseline = top1 = topk = words = 0
    for s in sentences:
        for i, w in enumerate(s):
            ctx = s[max(0, i - 2) : i]
            baseline += len(w) + 1
            first = suggest(tables, vocab, ctx, "", k)
            words += 1
            top1 += bool(first) and first[0] == w
            topk += w in first
            cost = 0
            for j in range(len(w) + 1):
                if w in suggest(tables, vocab, ctx, w[:j], k):
                    cost = j + 1
                    break
            else:
                cost = len(w) + 1
            typed += cost
    return {
        "keystroke_savings_pct": round(100 * (1 - typed / baseline), 1),
        "top1_next_word_pct": round(100 * top1 / words, 1),
        f"top{k}_next_word_pct": round(100 * topk / words, 1),
        "words": words,
    }
