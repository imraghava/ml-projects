"""Interpolated Kneser-Ney n-gram language model, written from scratch.

P_KN(w | ctx) = max(c(ctx·w) − D, 0) / c(ctx·)  +  D · N1+(ctx·) / c(ctx·) · P_KN(w | shorter ctx)

Lower orders use *continuation* counts (how many distinct words precede w) instead of raw
counts: "francisco" is frequent but only ever follows "san", so it should not be suggested
after arbitrary words. That is the core Kneser-Ney idea. The lowest order is interpolated
with a uniform distribution so unseen words still get probability.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

BOS, EOS, UNK = "<s>", "</s>", "<unk>"


class KneserNey:
    def __init__(self, order: int = 3, discount: float = 0.75, min_count: int = 2):
        self.n, self.d, self.min_count = order, discount, min_count

    # ------------------------------------------------------------------ training
    def fit(self, sentences: list[list[str]]) -> KneserNey:
        freq = Counter(w for s in sentences for w in s)
        self.vocab = {w for w, c in freq.items() if c >= self.min_count} | {EOS, UNK}
        self.unigram_freq = Counter()
        highest: Counter = Counter()
        for s in sentences:
            toks = [BOS] * (self.n - 1) + [self._map(w) for w in s] + [EOS]
            self.unigram_freq.update(toks[self.n - 1 :])
            for i in range(self.n - 1, len(toks)):
                highest[tuple(toks[i - self.n + 1 : i + 1])] += 1

        # counts[k][ngram] for k = n (raw counts) down to 1 (continuation counts)
        self.counts: dict[int, Counter] = {self.n: highest}
        for k in range(self.n - 1, 0, -1):
            cont = Counter()
            for ng in self.counts[k + 1]:
                cont[ng[1:]] += 1
            self.counts[k] = cont

        # per-context totals and number of distinct followers, for each order
        self.ctx_total = {k: defaultdict(int) for k in self.counts}
        self.ctx_types = {k: defaultdict(int) for k in self.counts}
        self.followers = {k: defaultdict(dict) for k in self.counts}
        for k, table in self.counts.items():
            for ng, c in table.items():
                ctx, w = ng[:-1], ng[-1]
                self.ctx_total[k][ctx] += c
                self.ctx_types[k][ctx] += 1
                self.followers[k][ctx][w] = c
        return self

    def _map(self, w: str) -> str:
        return w if w in self.vocab else UNK

    # ------------------------------------------------------------------ probability
    def prob(self, word: str, context: tuple[str, ...]) -> float:
        word = self._map(word) if word != EOS else EOS
        context = tuple(self._map(w) if w != BOS else BOS for w in context)[-(self.n - 1) :] if self.n > 1 else ()
        context = (BOS,) * (self.n - 1 - len(context)) + context
        return self._p(word, context, self.n)

    def _p(self, w: str, ctx: tuple[str, ...], k: int) -> float:
        if k == 1:
            total = self.ctx_total[1][()]
            types = self.ctx_types[1][()]
            uniform = 1 / len(self.vocab)
            return max(self.counts[1].get((w,), 0) - self.d, 0) / total + self.d * types / total * uniform
        ctx = ctx[-(k - 1) :]
        total = self.ctx_total[k].get(ctx, 0)
        lower = self._p(w, ctx[1:], k - 1)
        if total == 0:
            return lower
        c = self.counts[k].get(ctx + (w,), 0)
        return max(c - self.d, 0) / total + self.d * self.ctx_types[k][ctx] / total * lower

    def perplexity(self, sentences: list[list[str]]) -> float:
        log_sum, n_tokens = 0.0, 0
        for s in sentences:
            toks = [BOS] * (self.n - 1) + list(s) + [EOS]
            for i in range(self.n - 1, len(toks)):
                log_sum += math.log(self.prob(toks[i], tuple(toks[i - self.n + 1 : i])))
                n_tokens += 1
        return math.exp(-log_sum / n_tokens)

    def rank(
        self, context: tuple[str, ...], candidates: list[str] | None = None, k: int = 10, order: int | None = None
    ) -> list[tuple[str, float]]:
        """Top-k candidates by KN probability; `order` < n scores with the lower-order distribution only."""
        cands = candidates or [w for w in self.vocab if w not in (UNK,)]
        if order is None or order == self.n:
            score = lambda w: self.prob(w, context)  # noqa: E731
        else:
            ctx = tuple(context)[-(order - 1) :] if order > 1 else ()
            score = lambda w: self._p(w, ctx, order)  # noqa: E731
        return sorted(((w, score(w)) for w in cands), key=lambda x: (-x[1], x[0]))[:k]
