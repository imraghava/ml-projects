"""Words to vectors: a tokenizer and TF-IDF, written from scratch (pure Python, so it runs in Pyodide as is).

Settings were fixed before any result was seen and never tuned: lowercase words of 3+ letters, a short English
stop list, plurals folded ("models" -> "model"), sublinear term frequency, smoothed IDF, words in at least 2 READMEs.
"""

from __future__ import annotations

import math
import re
from collections import Counter

STOP = set("""
a about above after again against all also am an and any are as at be because been before being below between both
but by can could did do does doing down during each either else even every few for from further get gets got had has
have having he her here hers him his how i if in into is it its itself just let like make makes many may me more most
much must my no nor not now of off on once one only or other our ours out over own per same she should so some such
than that the their theirs them then there these they this those through to too two under until up upon us use used
uses using very via was we well were what when where which while who whom why will with within without would yes yet
you your yours three four five six seven eight nine ten first second next last new way ways get see shows show
""".split())

WORD = re.compile(r"[a-z][a-z+#]*")


def fold(w: str) -> str:
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def tokens(text: str) -> list[str]:
    return [fold(w) for w in WORD.findall(text.lower()) if len(w) >= 3 and w not in STOP]


Vec = dict[str, float]


def normalize(v: Vec) -> Vec:
    n = math.sqrt(sum(x * x for x in v.values()))
    return {k: x / n for k, x in v.items()} if n > 0 else {}


def cosine(a: Vec, b: Vec) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(k, 0.0) for k, x in a.items())


def mean(vectors: list[Vec]) -> Vec:
    out: Vec = {}
    for v in vectors:
        for k, x in v.items():
            out[k] = out.get(k, 0.0) + x / len(vectors)
    return normalize(out)


class Tfidf:
    """Fit on one set of documents (the built projects); transform anything with that vocabulary."""

    def __init__(self, min_df: int = 2):
        self.min_df = min_df
        self.idf: dict[str, float] = {}

    def fit(self, docs: list[str]) -> Tfidf:
        df = Counter()
        for d in docs:
            df.update(set(tokens(d)))
        n = len(docs)
        self.idf = {w: math.log((1 + n) / (1 + c)) + 1 for w, c in sorted(df.items()) if c >= self.min_df}
        return self

    def transform(self, doc: str) -> Vec:
        tf = Counter(t for t in tokens(doc) if t in self.idf)
        return normalize({w: (1 + math.log(c)) * self.idf[w] for w, c in sorted(tf.items())})

    def top_terms(self, v: Vec, n: int = 6) -> list[str]:
        return [w for w, _ in sorted(v.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]
