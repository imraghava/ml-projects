"""Runs against whichever scorer STRANGER_SCORER points to. In CI that is the real C# build, and
STRANGER_PARITY points to the C# trainer's reference verdicts, which must match exactly."""
import json
import os
from pathlib import Path

import pytest

from scorer_client import Scorer

HERE = Path(__file__).resolve().parent
SCORER = os.environ.get("STRANGER_SCORER", str(HERE / "fake_scorer.py"))
PARITY = os.environ.get("STRANGER_PARITY")


@pytest.fixture(scope="module")
def scorer():
    s = Scorer(SCORER)
    yield s
    s.close()


def test_scorer_answers_every_message_in_order(scorer):
    a = scorer.check("hi, where are you from?")
    b = scorer.check("mail me at me@example.com")
    assert a["allowed"] and a["label"] == "Safe"
    assert b["masked"] == "mail me at [hidden]" and b["hidden"]


@pytest.mark.skipif(not PARITY, reason="set STRANGER_PARITY to the C# reference verdicts")
def test_python_edition_matches_the_csharp_app_exactly(scorer):
    reference = json.loads(Path(PARITY).read_text())
    mismatches = []
    for r in reference:
        v = scorer.check(r["text"])
        if v["label"] != r["label"] or v["allowed"] != r["allowed"] or abs(v["risk"] - r["risk"]) > 1e-6:
            mismatches.append((r["text"], r["label"], v["label"], r["risk"], v["risk"]))
    assert len(reference) > 1000
    assert mismatches == []
