"""Render demo.mp4 / demo.gif for projects 06 + 08."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GRAY, GREEN, WHITE, bars_scene, bullets_scene, chips_scene, flow_scene, main, outro_scene,
    stats_scene, terminal_scene, title_scene,
)

B = json.load(open(os.path.join(HERE, "..", "docs", "benchmark.json")))
S, BT = B["single_loan"], B["batch_100_loans"]

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECTS 06 + 08  ·  MLOPS", "Loan Risk API",
                             ["The project 03 model as a production service:",
                              "packaged, versioned, validated, containerised, CI-tested."]), 5),
    ("02_problem", bullets_scene("THE PROBLEM", "A model in a notebook isn't a product", [
        ("Other systems need predictions over HTTP, in milliseconds", BLUE),
        ("Every answer must be traceable to an exact model version", AMBER),
        ("A corrupted or swapped model file must never be served", AMBER),
        ("Bad input must be rejected, not silently scored", AMBER),
    ], "Packaging (08) + serving (06), automated end to end."), 7),
    ("03_flow", flow_scene("ARCHITECTURE", "From source code to a running container", [
        ("Wheelhouse", "all dependencies built once:\nsame versions everywhere", WHITE),
        ("Versioned bundle", "model + metrics + schema\n+ SHA-256 fingerprint", WHITE),
        ("Verify", "checksum checked on load:\ntampered file = refuse", AMBER),
        ("Slim image", "non-root, healthcheck,\nno training libraries", WHITE),
        ("FastAPI", "Pydantic validation,\nrequest IDs, JSON logs", WHITE),
        ("CI/CD", "build, smoke-test, bench,\npublish to GHCR", GREEN),
    ]), 7),
    ("04_build", terminal_scene("PACKAGING · PROJECT 08", "Build and verify a versioned model bundle", [
        (0.5, "cmd", "loanserve build --version 1.0.0"),
        (1.5, "out", '"metrics_holdout": {"roc_auc": 0.8471, "pr_auc": 0.5024, "brier": 0.0659}'),
        (1.9, "out", '"sha256": "07c292350b0e09760f14591bcbbaf7755d2b5996…"'),
        (2.6, "cmd", "loanserve verify"),
        (3.4, "ok", "OK  loan-default-champion v1.0.0  sha256 07c292350b0e0976…"),
        (4.2, "cmd", "echo tampered >> models/current/model.joblib && loanserve verify"),
        (5.6, "warn", "BundleIntegrityError: model.joblib checksum aeeadf626588… does not match"),
        (5.9, "warn", "                     metadata 07c292350b0e…; refusing to serve"),
    ], "The service will not start on a model it can't verify"), 8),
    ("05_predict", terminal_scene("SERVING · PROJECT 06", "One loan in, a decision out", [
        (0.5, "cmd", "curl -X POST localhost:8000/predict -d @loan.json"),
        (1.6, "ok", '{"loan_id": "L-1001", "p_default": 0.1303, "risk_band": "medium",'),
        (1.9, "ok", ' "recommended_action": "field_visit",'),
        (2.2, "out", ' "expected_values": [no_action 119.89, auto_reminder 429.62,'),
        (2.5, "out", '                     agent_call 866.19, field_visit 1066.89, legal_notice 812.70],'),
        (2.8, "out", ' "model_version": "1.0.0"}'),
        (3.6, "cmd", "curl -X POST localhost:8000/predict -d '{\"credit_score\": 999, ...}'"),
        (4.8, "warn", "422  credit_score: Input should be less than or equal to 850"),
        (5.6, "cmd", "curl localhost:8000/metrics"),
        (6.4, "out", 'loanserve_requests_total{path="/predict"} 354   loanserve_predictions_total 6153'),
    ], "Every response: x-request-id, x-process-time-ms, model version"), 9),
    ("06_latency", bars_scene("PERFORMANCE", "Measured latency (2 workers, 2-core machine)",
                              "Milliseconds per request; lower is better", [
                                  ("Single loan · p50", S["p50_ms"], BLUE),
                                  ("Single loan · p95", S["p95_ms"], GRAY),
                                  ("Batch of 100 · p50", BT["p50_ms"], GREEN),
                                  ("Batch of 100 · p95", BT["p95_ms"], GRAY),
                              ], lambda v: f"{v:.0f} ms", 120,
                              ("~48×", f"throughput with batching: {BT['requests_per_s'] * 100:,.0f} loans/s",
                               f"vs {S['requests_per_s']:.0f} loans/s one at a time")), 7),
    ("07_stats", stats_scene("CI/CD", "Every push is packaged, tested and shipped", [
        ("11", "unit + API tests\n(incl. tamper detection)", GREEN),
        ("422", "invalid input\nrejected, never scored", AMBER),
        ("non-root", "container user\nchecked in CI", BLUE),
        ("GHCR", "image published\non every main push", GREEN),
    ], "XGBoost and other training-only libraries never reach the serving image."), 6),
    ("08_stack", chips_scene("TECH", "How it's built", [
        ("FastAPI", BLUE), ("Pydantic v2", BLUE), ("uvicorn", BLUE), ("scikit-learn", BLUE),
        ("Wheels + wheelhouse", GREEN), ("SHA-256 bundles", GREEN), ("Model metadata", GREEN),
        ("Prometheus metrics", GREEN), ("Docker multi-stage", AMBER), ("BuildKit mounts", AMBER),
        ("GitHub Actions", AMBER), ("GHCR registry", AMBER),
    ], ["Same library versions in training and serving (one wheelhouse)",
        "Every prediction traceable to a model version and git SHA",
        "Smoke test + benchmark run against the real container in CI"]), 7),
    ("09_outro", outro_scene([
        "git clone https://github.com/imraghava/ml-projects && cd ml-projects",
        "docker build -f 06-model-serving/Dockerfile -t loan-risk-api .",
        "docker run --rm -p 8000:8000 loan-risk-api",
        "open http://localhost:8000/docs",
    ], [("github.com/imraghava/ml-projects/tree/main/06-model-serving", BLUE)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Loan Risk API")
