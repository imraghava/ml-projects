"""What the web page calls, through Pyodide. Every function takes and returns JSON strings."""

from __future__ import annotations

import json

from .model import Review, load

_rv: Review | None = None


def init(data_dir: str) -> str:
    global _rv
    _rv = Review(load(data_dir))
    return json.dumps({"projects": len(_rv.projects), "vocabulary": len(_rv.tfidf.idf)})


def _r() -> Review:
    if _rv is None:
        raise RuntimeError("call init() first")
    return _rv


def clusters(k: int) -> str:
    return json.dumps(_r().clusters(int(k)))


def similar(num: int) -> str:
    rv = _r()
    out = []
    for n, s in rv.similar(int(num), 3):
        p = next(q for q in rv.projects if q["num"] == n)
        out.append({"num": n, "title": p["title"], "language": p["language"], "sim": round(s, 4)})
    return json.dumps(out)


def classify(text: str) -> str:
    rv = _r()
    fam, sims = rv.family_of(text)
    num, sim = rv.nearest_built(text)
    p = next(q for q in rv.projects if q["num"] == num)
    known = [t for t in rv.tfidf.transform(text)]
    return json.dumps({"family": fam, "sims": {k: round(v, 4) for k, v in sims.items()},
                       "nearest": {"num": num, "title": p["title"], "sim": round(sim, 4)},
                       "novelty": round(1 - sim, 4), "known_words": sorted(known)[:40]})


def recommend(liked_json: str, n: int = 5) -> str:
    liked = [int(x) for x in json.loads(liked_json)]
    return json.dumps(_r().recommend(liked or None, int(n)))
