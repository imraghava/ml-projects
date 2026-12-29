"""BM25 search over the evidence (written from scratch: no search library)."""
import math
import re
from collections import Counter

from .case import render

TOKEN = re.compile(r"[a-z0-9]+(?:[._:-][a-z0-9]+)*")
STOP = set("the a an of to and or in on at for by with from was were is are be been did does do what which who whom when "
           "how much many that this these those it its as after before into has have had any about there their".split())


def tokens(text):
    out = []
    for t in TOKEN.findall(text.lower()):
        if t in STOP:
            continue
        out.append(t)
        parts = re.split(r"[._:-]", t)
        if len(parts) > 1:  # kestrel_bom_2026.xlsx also matches "bom", 23:05 also matches "23"
            out.extend(p for p in parts if p and p not in STOP)
    return out


class BM25:
    def __init__(self, items, k1=1.2, b=0.75):
        self.items = items
        self.docs = [tokens(render(it)) for it in items]
        self.k1, self.b = k1, b
        self.avg = sum(len(d) for d in self.docs) / len(self.docs)
        df = Counter(t for d in self.docs for t in set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.tf = [Counter(d) for d in self.docs]

    def search(self, query, k=5):
        q = tokens(query)
        scores = []
        for i, (tf, d) in enumerate(zip(self.tf, self.docs)):
            s = 0.0
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * len(d) / self.avg))
            scores.append((s, i))
        scores.sort(key=lambda x: (-x[0], x[1]))
        return [(self.items[i], s) for s, i in scores[:k] if s > 0]
