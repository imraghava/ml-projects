"""The year-in-review model: cluster the built projects by their READMEs, find each one's nearest neighbours,
name the family of an idea, and rank the planned ideas by how new they are.

Honest set-up:
- The family labels in data/built.csv and data/planned.csv were written by hand (by Claude, from the titles and the
  AI part of each project) before any model code existed. They are a judgement, not ground truth.
- Clustering never sees the labels: the number of clusters is chosen by the silhouette score alone.
- The 31 planned ideas are the held-out test: one-line descriptions the model never saw, scored once.
"""

from __future__ import annotations

import csv
import json
import os
import random
from collections import Counter

from .cluster import adjusted_rand, best_kmeans, purity, silhouette
from .text import Tfidf, Vec, cosine, mean, tokens

K_RANGE = range(3, 9)
RESTARTS = 50


def load(data_dir: str) -> dict:
    with open(os.path.join(data_dir, "repo.json"), encoding="utf-8") as f:
        repo = json.load(f)
    with open(os.path.join(data_dir, "planned.csv"), encoding="utf-8") as f:
        planned = list(csv.DictReader(f))
    with open(os.path.join(data_dir, "families.csv"), encoding="utf-8") as f:
        families = list(csv.DictReader(f))
    return {"repo": repo, "planned": planned, "families": families}


def idea_text(p: dict) -> str:
    return p["title"] + ". " + p["ai_part"]


class Review:
    def __init__(self, data: dict):
        self.data = data
        self.projects = data["repo"]["projects"]
        self.planned = data["planned"]
        self.families = [f["family"] for f in data["families"]]
        self.tfidf = Tfidf().fit([p["text"] for p in self.projects])
        self.vecs = [self.tfidf.transform(p["text"]) for p in self.projects]
        self.labels = [p["family"] for p in self.projects]
        self.centroids = {f: mean([v for v, lab in zip(self.vecs, self.labels) if lab == f])
                          for f in self.families if f in self.labels}

    # ---- unsupervised: clusters ----
    def choose_k(self) -> tuple[int, dict[int, float]]:
        scores = {k: silhouette(self.vecs, best_kmeans(self.vecs, k, RESTARTS)) for k in K_RANGE}
        return max(scores, key=lambda k: (round(scores[k], 9), -k)), scores

    def clusters(self, k: int) -> list[dict]:
        assign = best_kmeans(self.vecs, k, RESTARTS)
        out = []
        for c in sorted(set(assign)):
            idx = [i for i, a in enumerate(assign) if a == c]
            centre = mean([self.vecs[i] for i in idx])
            out.append({"cluster": c, "terms": self.tfidf.top_terms(centre, 6),
                        "members": [self.projects[i]["num"] for i in idx],
                        "families": dict(Counter(self.labels[i] for i in idx).most_common())})
        return out

    # ---- neighbours ----
    def similar(self, num: int, n: int = 3) -> list[tuple[int, float]]:
        i = next(j for j, p in enumerate(self.projects) if p["num"] == num)
        sims = [(self.projects[j]["num"], cosine(self.vecs[i], self.vecs[j])) for j in range(len(self.vecs)) if j != i]
        return sorted(sims, key=lambda t: (-t[1], t[0]))[:n]

    # ---- supervised: name the family of an idea (nearest centroid) ----
    def family_of(self, text: str) -> tuple[str, dict[str, float]]:
        v = self.tfidf.transform(text)
        sims = {f: cosine(v, c) for f, c in self.centroids.items()}
        return max(sims, key=lambda f: (sims[f], f)), sims

    def nearest_built(self, text: str) -> tuple[int, float]:
        v = self.tfidf.transform(text)
        sims = [(p["num"], cosine(v, w)) for p, w in zip(self.projects, self.vecs)]
        return max(sims, key=lambda t: (t[1], -t[0]))

    def novelty(self, text: str) -> float:
        """1 - similarity to the closest built project: 1.0 means it shares no weighted words with anything built."""
        return 1 - self.nearest_built(text)[1]

    def word_overlap_family(self, text: str) -> str:
        """Baseline: the family of the built project that shares the most distinct words (Jaccard), no weighting."""
        t = set(tokens(text))
        best, best_s = None, -1.0
        for p in self.projects:
            s = set(tokens(p["text"]))
            j = len(t & s) / len(t | s) if t | s else 0.0
            if j > best_s:
                best, best_s = p["family"], j
        return best

    def recommend(self, liked: list[int] | None = None, n: int = 5) -> list[dict]:
        """Rank the planned ideas: with no likes by novelty (gaps first), else by similarity to what you liked."""
        rows = []
        liked_vec: Vec | None = None
        if liked:
            liked_vec = mean([v for p, v in zip(self.projects, self.vecs) if p["num"] in liked])
        for p in self.planned:
            text = idea_text(p)
            num, sim = self.nearest_built(text)
            fam, _ = self.family_of(text)
            score = cosine(self.tfidf.transform(text), liked_vec) if liked_vec else 1 - sim
            rows.append({"day": int(p["day"]), "date": p["date"], "language": p["language"], "title": p["title"],
                         "ai_part": p["ai_part"], "family_label": p["family"], "family_model": fam,
                         "nearest": num, "nearest_sim": round(sim, 4), "novelty": round(1 - sim, 4),
                         "score": round(score, 4)})
        rows.sort(key=lambda r: (-r["score"], r["day"]))
        return rows[:n] if n else rows


def neighbour_precision(rv: Review, n: int = 3) -> float:
    hits = 0
    for p in rv.projects:
        hits += sum(1 for num, _ in rv.similar(p["num"], n)
                    if next(q for q in rv.projects if q["num"] == num)["family"] == p["family"])
    return hits / (n * len(rv.projects))


def random_neighbour_precision(rv: Review) -> float:
    c = Counter(rv.labels)
    N = len(rv.labels)
    return sum((c[lab] - 1) / (N - 1) for lab in rv.labels) / N


def random_ari(labels: list[str], sizes: list[int], trials: int = 2000, seed: int = 7) -> float:
    rng = random.Random(seed)
    base = [c for c, s in enumerate(sizes) for _ in range(s)]
    total = 0.0
    for _ in range(trials):
        rng.shuffle(base)
        total += adjusted_rand(base, labels)
    return total / trials


def experiments(data: dict) -> dict:
    rv = Review(data)
    k, sil = rv.choose_k()
    clusters = rv.clusters(k)
    assign = [0] * len(rv.projects)
    for c in clusters:
        for num in c["members"]:
            assign[next(i for i, p in enumerate(rv.projects) if p["num"] == num)] = c["cluster"]
    lang = [p["language"] for p in rv.projects]
    sizes = [len(c["members"]) for c in clusters]

    test = []
    for p in rv.planned:
        text = idea_text(p)
        fam, _ = rv.family_of(text)
        test.append({"day": int(p["day"]), "title": p["title"].split(":")[0], "label": p["family"], "model": fam,
                     "overlap": rv.word_overlap_family(text), "novelty": round(rv.novelty(text), 4),
                     "nearest": rv.nearest_built(text)[0]})
    majority = Counter(rv.labels).most_common(1)[0][0]
    n = len(test)

    def acc(key):
        return sum(1 for t in test if t[key] == t["label"]) / n

    seen = [t for t in test if t["label"] in rv.centroids]
    by_family = {}
    for f in rv.families:
        rows = [t for t in test if t["label"] == f]
        if rows:
            by_family[f] = {"ideas": len(rows), "model_right": sum(t["model"] == f for t in rows),
                            "mean_novelty": round(sum(t["novelty"] for t in rows) / len(rows), 4)}
    novelty_rank = sorted(test, key=lambda t: (-t["novelty"], t["day"]))
    return {
        "data": {"projects": len(rv.projects), "planned_ideas": n, "vocabulary": len(rv.tfidf.idf),
                 "cutoff": data["repo"]["cutoff"][:7], "cutoff_day": data["repo"]["cutoff_day"]},
        "clustering": {
            "k_chosen": k, "silhouette": {str(kk): round(s, 4) for kk, s in sil.items()},
            "ari_vs_families": round(adjusted_rand(assign, rv.labels), 4),
            "purity": round(purity(assign, rv.labels), 4),
            "baseline_language_ari": round(adjusted_rand(lang, rv.labels), 4),
            "baseline_language_purity": round(purity([sorted(set(lang)).index(x) for x in lang], rv.labels), 4),
            "baseline_random_ari": round(random_ari(rv.labels, sizes), 4),
            "clusters": clusters,
        },
        "neighbours": {"precision_at_3": round(neighbour_precision(rv), 4),
                       "random_precision": round(random_neighbour_precision(rv), 4)},
        "test": {
            "ideas": n, "model_accuracy": round(acc("model"), 4), "overlap_accuracy": round(acc("overlap"), 4),
            "majority_family": majority,
            "majority_accuracy": round(sum(1 for t in test if t["label"] == majority) / n, 4),
            "ideas_in_seen_families": len(seen),
            "model_accuracy_seen": round(sum(1 for t in seen if t["model"] == t["label"]) / len(seen), 4),
            "by_family": by_family,
            "most_novel": [{"day": t["day"], "title": t["title"], "label": t["label"], "novelty": t["novelty"]}
                           for t in novelty_rank[:5]],
            "rows": test,
        },
    }
