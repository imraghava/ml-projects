import json

import pytest
from fastapi.testclient import TestClient

from loanserve import api
from loanserve.bundle import BundleIntegrityError, build, load

GOOD = {
    "loan_id": "L-1",
    "loan_amount": 25000,
    "outstanding_balance": 18400,
    "interest_rate": 0.14,
    "term_months": 48,
    "annual_income": 62000,
    "debt_to_income": 0.41,
    "credit_score": 640,
    "employment_years": 3.5,
    "missed_payments_12m": 2,
    "days_past_due": 45,
    "collateral_value": 0,
    "num_open_accounts": 4,
    "months_on_book": 14,
    "loan_type": "personal",
    "employment_type": "salaried",
    "region": "south",
    "channel": "online",
}


@pytest.fixture(scope="session")
def bundle_dir(tmp_path_factory):
    d = tmp_path_factory.mktemp("bundle")
    build(d, n_rows=4000, model_version="9.9.9")
    return d


@pytest.fixture()
def client(bundle_dir, monkeypatch):
    monkeypatch.setenv("MODEL_DIR", str(bundle_dir))
    with TestClient(api.app) as c:
        yield c


def test_bundle_metadata_is_complete(bundle_dir):
    meta = json.loads((bundle_dir / "metadata.json").read_text())
    assert meta["model_version"] == "9.9.9" and len(meta["sha256"]) == 64
    assert {"roc_auc", "pr_auc", "brier"} <= set(meta["metrics_holdout"])
    assert "credit_score" in meta["input_schema"]["numeric"]


def test_tampered_model_is_refused(bundle_dir, tmp_path):
    for f in ("model.joblib", "metadata.json"):
        (tmp_path / f).write_bytes((bundle_dir / f).read_bytes())
    with (tmp_path / "model.joblib").open("ab") as fh:
        fh.write(b"tampered")
    with pytest.raises(BundleIntegrityError):
        load(tmp_path)


def test_health_and_model_endpoints(client):
    assert client.get("/health").json() == {"status": "ok", "model_version": "9.9.9", "api_version": "1.0.0"}
    assert client.get("/model").json()["model_name"] == "loan-default-champion"


def test_predict_returns_probability_action_and_values(client):
    r = client.post("/predict", json=GOOD)
    assert r.status_code == 200 and r.headers["x-request-id"]
    body = r.json()
    assert 0 <= body["p_default"] <= 1 and body["risk_band"] in {"low", "medium", "high"}
    best = max(body["expected_values"], key=lambda v: v["expected_net_value"])
    assert body["recommended_action"] == best["action"]


def test_riskier_borrower_scores_higher(client):
    safe = {
        **GOOD,
        "loan_id": "safe",
        "credit_score": 800,
        "debt_to_income": 0.1,
        "days_past_due": 0,
        "missed_payments_12m": 0,
    }
    risky = {
        **GOOD,
        "loan_id": "risky",
        "credit_score": 520,
        "debt_to_income": 0.9,
        "days_past_due": 120,
        "missed_payments_12m": 6,
    }
    preds = client.post("/predict/batch", json={"loans": [safe, risky]}).json()["predictions"]
    assert preds[1]["p_default"] > preds[0]["p_default"]


@pytest.mark.parametrize(
    "bad",
    [
        {"credit_score": 900},  # out of range
        {"region": "mars"},  # unknown category
        {"months_on_book": 60, "term_months": 24},  # inconsistent
        {"unexpected_field": 1},  # extra fields are rejected
    ],
)
def test_invalid_input_is_rejected(client, bad):
    assert client.post("/predict", json={**GOOD, **bad}).status_code == 422


def test_batch_limits(client):
    assert client.post("/predict/batch", json={"loans": []}).status_code == 422


def test_metrics_count_requests(client):
    client.post("/predict", json=GOOD)
    text = client.get("/metrics").text
    assert 'loanserve_requests_total{path="/predict"}' in text and "loanserve_predictions_total" in text
