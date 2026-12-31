import json
import math
import random
import subprocess
from pathlib import Path

import pytest

from review import api
from review.cluster import adjusted_rand, best_kmeans, purity, silhouette
from review.model import Review, experiments, idea_text, load
from review.sqlfile import parse
from review.tables import csv_texts, setup_sql
from review.text import Tfidf, cosine, fold, normalize, tokens

ROOT = Path(__file__).resolve().parents[1]
DATA = str(ROOT / "data")


@pytest.fixture(scope="module")
def data():
    return load(DATA)


@pytest.fixture(scope="module")
def rv(data):
    return Review(data)


def test_tokens_fold_plurals_and_drop_stop_words():
    assert tokens("The models are learning games, and the Policies") == ["model", "learning", "game", "policy"]
    assert fold("class") == "class" and fold("bus") == "bus" and fold("analysis") == "analysis"
    assert tokens("C# and C++ code") == ["c++", "code"]  # 3+ signs only


def test_tfidf_vectors_are_unit_length_and_ignore_unknown_words():
    tf = Tfidf(min_df=1).fit(["apple banana", "apple cherry", "banana banana cherry"])
    v = tf.transform("banana zebra banana")
    assert set(v) == {"banana"} and math.isclose(sum(x * x for x in v.values()), 1.0)
    assert tf.transform("zebra") == {}
    assert Tfidf(min_df=2).fit(["apple banana", "apple cherry"]).idf.keys() == {"apple"}


def test_cosine_of_normalized_vectors():
    a, b = normalize({"x": 1, "y": 1}), normalize({"x": 1})
    assert math.isclose(cosine(a, b), 1 / math.sqrt(2))
    assert cosine(a, {}) == 0


def test_adjusted_rand_known_values():
    assert adjusted_rand([0, 0, 1, 1], ["a", "a", "b", "b"]) == 1.0
    assert adjusted_rand([0, 0, 1, 1], [5, 5, 9, 9]) == 1.0
    # textbook example (Hubert & Arabie style): checked against scikit-learn when it's installed
    a = [0, 0, 0, 1, 1, 1, 2, 2]
    b = [0, 0, 1, 1, 2, 2, 2, 2]
    sk = pytest.importorskip("sklearn.metrics")
    assert math.isclose(adjusted_rand(a, b), sk.adjusted_rand_score(a, b))
    rng = random.Random(1)
    for _ in range(20):
        x = [rng.randrange(4) for _ in range(30)]
        y = [rng.randrange(3) for _ in range(30)]
        assert math.isclose(adjusted_rand(x, y), sk.adjusted_rand_score(x, y), abs_tol=1e-12)


def test_silhouette_matches_scikit_learn(rv):
    sk = pytest.importorskip("sklearn.metrics")
    np = pytest.importorskip("numpy")
    assign = best_kmeans(rv.vecs, 4, 10)
    vocab = sorted(rv.tfidf.idf)
    X = np.array([[v.get(w, 0.0) for w in vocab] for v in rv.vecs])
    assert math.isclose(silhouette(rv.vecs, assign), sk.silhouette_score(X, assign, metric="cosine"), abs_tol=1e-9)


def test_purity():
    assert purity([0, 0, 1, 1], ["a", "b", "b", "b"]) == 0.75


def test_kmeans_separates_obvious_groups_and_is_deterministic():
    docs = ["cat dog pet", "dog cat pet", "pet cat", "stock bond market", "market stock", "bond fund"]
    tf = Tfidf(min_df=1).fit(docs)
    vecs = [tf.transform(d) for d in docs]
    a = best_kmeans(vecs, 2, 10)
    assert a == [0, 0, 0, 1, 1, 1]
    assert best_kmeans(vecs, 2, 10) == a


def test_family_model_on_clear_examples(rv):
    assert rv.family_of("A chatbot that answers questions from documents with a language model")[0] == "text"
    assert rv.family_of("Q-learning agents play a repeated game and learn to cooperate")[0] == "agents"
    assert rv.family_of("Route search on a street map with Dijkstra")[0] == "search"


def test_recommend_orders_and_likes(rv):
    gaps = rv.recommend(None, 0)
    assert len(gaps) == len(rv.planned) and gaps == sorted(gaps, key=lambda r: (-r["novelty"], r["day"]))
    liked = rv.recommend([12, 20, 24], 3)  # three game-theory projects
    assert all(r["family_model"] == "agents" for r in liked)


def test_api_round_trip():
    info = json.loads(api.init(DATA))
    assert info["projects"] == 24
    assert len(json.loads(api.similar(26))) == 3
    c = json.loads(api.classify("predict next week's sales with regression"))
    assert c["family"] in {"tabular", "search", "text", "agents"} and 0 <= c["novelty"] <= 1
    assert len(json.loads(api.recommend("[]", 5))) == 5
    assert sum(len(x["members"]) for x in json.loads(api.clusters(3))) == 24


def test_test_ideas_are_not_in_training(data):
    built_text = " ".join(p["text"] for p in data["repo"]["projects"])
    for p in data["planned"]:
        assert p["title"] not in built_text
        assert idea_text(p)


def test_results_are_reproducible(data):
    committed = json.loads((ROOT / "reports" / "results.json").read_text())
    assert experiments(data) == committed


def test_sql_dashboard_runs_and_agrees_with_the_data(tmp_path, data):
    duckdb = pytest.importorskip("duckdb")
    for name, text in csv_texts(DATA).items():
        (tmp_path / f"{name}.csv").write_text(text)
    con = duckdb.connect()
    con.execute(setup_sql(str(tmp_path) + "/"))
    queries = parse((ROOT / "sql" / "dashboard.sql").read_text())
    assert set(queries) >= {"kpis", "by_language", "lines_by_language", "commits_per_day", "families"}
    for q in queries.values():
        con.execute(q).fetchall()
    cur = con.execute(queries["kpis"])
    k = dict(zip([d[0] for d in cur.description], cur.fetchone()))
    projects = data["repo"]["projects"]
    assert k["projects"] == 24 and k["planned"] == 31
    assert k["commits"] == data["repo"]["total_commits"]
    assert k["lines"] == sum(sum(p["loc"].values()) for p in projects)
    assert k["live_apps"] == sum(1 for p in projects if p["live"])
    fam = {r[0]: (r[1], r[2]) for r in con.execute(queries["families"]).fetchall()}
    assert fam["vision"] == (0, 2)
    days = con.execute(queries["commits_per_day"]).fetchall()
    assert days[-1][2] == k["commits"]


def test_collect_reproduces_the_committed_snapshot(tmp_path):
    """Needs the full git history (CI checks out with fetch-depth 0)."""
    cutoff = json.loads((ROOT / "data" / "repo.json").read_text())["cutoff"]
    if subprocess.run(["git", "cat-file", "-e", cutoff], cwd=ROOT, capture_output=True).returncode != 0:
        pytest.skip("cutoff commit not in this clone")
    before = (ROOT / "data" / "repo.json").read_bytes()
    subprocess.run(["python3", "scripts/collect.py"], cwd=ROOT, check=True, capture_output=True)
    assert (ROOT / "data" / "repo.json").read_bytes() == before
