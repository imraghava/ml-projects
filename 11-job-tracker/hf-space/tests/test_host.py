"""Runs against whichever scorer JOBPILOT_SCORER points to (the fake one by default). In CI it is the
real C# build, and JOBPILOT_PARITY points to the C# trainer's reference results, which must match exactly."""
import json
import os
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
os.environ.setdefault("JOBPILOT_SCORER", str(HERE / "fake_scorer.py"))
os.environ.setdefault("JOBPILOT_WWW", str(HERE.parents[1] / "src" / "JobPilot.Web" / "wwwroot"))

from fastapi.testclient import TestClient  # noqa: E402

import app as host  # noqa: E402

client = TestClient(host.app)
PARITY = os.environ.get("JOBPILOT_PARITY")


def test_serves_the_tracker_page():
    r = client.get("/tracker/")
    assert r.status_code == 200 and "JobPilot" in r.text and "app.js" in r.text
    assert client.get("/tracker/app.js").status_code == 200


def test_analyze_endpoint_matches_the_csharp_contract():
    r = client.post("/api/analyze", json={"title": "Senior Software Engineer", "posting": "C# and SQL, remote", "resume": "C#"})
    assert r.status_code == 200
    a = r.json()
    for key in ["family", "occupation", "seniority", "workMode", "employmentType", "yearsExperience", "salary", "skills", "match"]:
        assert key in a
    assert a["family"]["alternatives"][0]["code"] == a["family"]["code"]


def test_empty_request_is_rejected():
    assert client.post("/api/analyze", json={"title": " "}).status_code == 400


def test_gradio_page_at_the_root_shows_the_tracker():
    r = client.get("/")
    assert r.status_code == 200
    assert client.get("/health").json() == {"status": "ok"}   # API routes still win over Gradio


@pytest.mark.skipif(not PARITY, reason="set JOBPILOT_PARITY to the C# reference results")
def test_python_host_returns_exactly_what_the_csharp_app_returns():
    reference = json.loads(Path(PARITY).read_text())
    assert len(reference) >= 40
    for r in reference:
        got = client.post("/api/analyze", json={"title": r["title"], "posting": r["posting"], "resume": r["resume"]}).json()
        assert got == r["analysis"], r["title"]
