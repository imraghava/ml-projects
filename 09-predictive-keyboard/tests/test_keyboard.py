import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest

from keyboard.corpus import clean, sentences
from keyboard.export_web import export
from keyboard.ngram import EOS, UNK, KneserNey
from keyboard.suggest import build_tables, simulate_typing, suggest

ROOT = Path(__file__).parents[1]
TOY = [
    s.split()
    for s in [
        "you can declare the path parameter",
        "you can declare the query parameter",
        "you can use the request body",
        "you can use the response model",
        "the request body is validated",
        "declare the response model in the decorator",
        "the path parameter is required",
        "you can also use dependencies",
    ]
    * 3
]


@pytest.fixture(scope="module")
def model():
    return KneserNey(3, min_count=1).fit(TOY)


def test_probabilities_sum_to_one(model):
    for ctx in [("you", "can"), ("declare", "the"), ("never", "seen")]:
        total = sum(model.prob(w, ctx) for w in model.vocab if w != UNK) + model.prob(UNK, ctx)
        assert math.isclose(total, 1.0, abs_tol=1e-9)


def test_context_changes_prediction(model):
    assert model.prob("declare", ("you", "can")) > model.prob("declare", ("the", "request"))
    assert model.rank(("you", "can"), k=1)[0][0] in {"declare", "use"}


def test_higher_order_lowers_perplexity_on_seen_patterns():
    test = [["you", "can", "declare", "the", "path", "parameter"]]
    assert KneserNey(3, min_count=1).fit(TOY).perplexity(test) < KneserNey(1, min_count=1).fit(TOY).perplexity(test)


def test_unknown_words_get_probability(model):
    assert 0 < model.prob("zebra", ("you", "can")) < 0.1


def test_corpus_cleaning_drops_code_and_markup():
    md = "# Title\n\nUse the `Depends` [helper](x.md).\n\n```python\nimport os\n```\n\nIt works well. Done here now."
    sents = sentences(clean(md))
    assert ["use", "the", "depends", "helper"] in sents and not any("import" in s for s in sents)


def test_suggestions_use_context_and_prefix(model):
    t = build_tables(model)
    assert suggest(t, model.vocab, ["you", "can"])[0] in {"declare", "use"}
    assert all(w.startswith("re") for w in suggest(t, model.vocab, ["the"], "re"))
    assert EOS not in suggest(t, model.vocab, ["is", "validated"])


def test_typing_simulation_saves_keystrokes(model):
    stats = simulate_typing(build_tables(model), model.vocab, TOY[:4])
    assert stats["keystroke_savings_pct"] > 30 and stats["top3_next_word_pct"] > 30


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js not installed")
def test_browser_engine_matches_python(tmp_path):
    from keyboard.corpus import load

    corpus = ROOT / "data" / "sentences.jsonl"
    train, test = load(corpus, "train"), load(corpus, "test")
    m = KneserNey(3).fit(train)
    tables = build_tables(m)
    export(tables, tmp_path / "model.json")
    cases = []
    for s in test[:250]:
        for i, w in enumerate(s):
            for j in (0, 1, 2):
                cases.append([s[max(0, i - 2) : i], w[:j]])
    (tmp_path / "cases.json").write_text(json.dumps(cases))
    run = subprocess.run(
        ["node", str(ROOT / "tests" / "parity.mjs"), str(tmp_path / "model.json"), str(tmp_path / "cases.json")],
        capture_output=True,
        text=True,
        check=True,
    )
    js = json.loads(run.stdout)
    py = [suggest(tables, m.vocab, ctx, prefix) for ctx, prefix in cases]
    agree = sum(a == b for a, b in zip(py, js, strict=True)) / len(cases)
    assert len(cases) > 5000 and agree == 1.0, agree
