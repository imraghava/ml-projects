"""Spherical k-means (k-means on cosine similarity), the silhouette score, and the adjusted Rand index. From scratch."""

from __future__ import annotations

import math
import random
from collections import Counter

from .text import Vec, cosine, mean


def kmeans(vectors: list[Vec], k: int, seed: int, iters: int = 50) -> tuple[list[int], float]:
    """One run with k-means++ seeding. Returns (cluster of each vector, total similarity to its centre)."""
    rng = random.Random(seed)
    n = len(vectors)
    centres = [vectors[rng.randrange(n)]]
    while len(centres) < k:
        d = [max(0.0, 1 - max(cosine(v, c) for c in centres)) for v in vectors]
        total = sum(d)
        r, acc, pick = rng.random() * total, 0.0, n - 1
        for i, x in enumerate(d):
            acc += x
            if acc >= r and x > 0:
                pick = i
                break
        centres.append(vectors[pick])
    assign = [-1] * n
    for _ in range(iters):
        new = [max(range(k), key=lambda j: (cosine(v, centres[j]), -j)) for v in vectors]
        if new == assign:
            break
        assign = new
        for j in range(k):
            members = [vectors[i] for i in range(n) if assign[i] == j]
            if members:
                centres[j] = mean(members)
    score = sum(cosine(v, centres[assign[i]]) for i, v in enumerate(vectors))
    return assign, score


def best_kmeans(vectors: list[Vec], k: int, restarts: int = 50, seed: int = 0) -> list[int]:
    best, best_score = None, -1.0
    for r in range(restarts):
        a, s = kmeans(vectors, k, seed * 1000 + r)
        if s > best_score + 1e-12:
            best, best_score = a, s
    return relabel(best)


def relabel(assign: list[int]) -> list[int]:
    """Number clusters in order of first appearance, so the same split always gets the same labels."""
    order: dict[int, int] = {}
    for a in assign:
        order.setdefault(a, len(order))
    return [order[a] for a in assign]


def silhouette(vectors: list[Vec], assign: list[int]) -> float:
    n = len(vectors)
    dist = [[1 - cosine(vectors[i], vectors[j]) for j in range(n)] for i in range(n)]
    clusters = sorted(set(assign))
    total = 0.0
    for i in range(n):
        own = [dist[i][j] for j in range(n) if assign[j] == assign[i] and j != i]
        if not own:
            continue  # a cluster of one scores 0
        a = sum(own) / len(own)
        b = min(sum(dist[i][j] for j in range(n) if assign[j] == c) / assign.count(c)
                for c in clusters if c != assign[i])
        total += (b - a) / max(a, b)
    return total / n


def _comb2(x: int) -> float:
    return x * (x - 1) / 2


def adjusted_rand(a: list, b: list) -> float:
    n = len(a)
    pairs = Counter(zip(a, b))
    sum_ij = sum(_comb2(c) for c in pairs.values())
    sum_a = sum(_comb2(c) for c in Counter(a).values())
    sum_b = sum(_comb2(c) for c in Counter(b).values())
    expected = sum_a * sum_b / _comb2(n)
    top = (sum_a + sum_b) / 2
    return 0.0 if math.isclose(top, expected) else (sum_ij - expected) / (top - expected)


def purity(assign: list[int], labels: list[str]) -> float:
    total = 0
    for c in set(assign):
        total += Counter(lab for a, lab in zip(assign, labels) if a == c).most_common(1)[0][1]
    return total / len(labels)
