"""FastAPI service for the loan-default model.

GET  /health          liveness + loaded model version
GET  /model           full bundle metadata (metrics, schema, versions, checksum)
POST /predict         score one loan, recommend a collection action
POST /predict/batch   score up to 1,000 loans in one call
GET  /metrics         Prometheus-format counters and latency
"""

from __future__ import annotations

import json
import logging
import os
import time
import uuid
from collections import Counter
from contextlib import asynccontextmanager

import numpy as np
import pandas as pd
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
from loan_recovery.data import FEATURES
from loan_recovery.policy import expected_values

from . import __version__
from .bundle import Bundle, load
from .schema import ActionValue, BatchRequest, BatchResponse, LoanApplication, Prediction

log = logging.getLogger("loanserve")
STATE: dict = {"bundle": None}
STATS = {"requests": Counter(), "errors": Counter(), "predictions": 0, "latency_sum": 0.0, "latency_count": 0}


def risk_band(p: float) -> str:
    return "low" if p < 0.05 else "medium" if p < 0.20 else "high"


@asynccontextmanager
async def lifespan(app: FastAPI):
    bundle_dir = os.environ.get("MODEL_DIR", "models/current")
    STATE["bundle"] = load(bundle_dir)
    log.info(json.dumps({"event": "model_loaded", "dir": bundle_dir, "version": STATE["bundle"].version}))
    yield
    STATE["bundle"] = None


app = FastAPI(
    title="Loan Risk API",
    version=__version__,
    lifespan=lifespan,
    description="Default-risk scoring and cost-aware collection recommendations (portfolio project 06).",
)


@app.middleware("http")
async def observe(request: Request, call_next):
    rid = request.headers.get("x-request-id", uuid.uuid4().hex[:12])
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    route = request.url.path
    STATS["requests"][route] += 1
    if response.status_code >= 400:
        STATS["errors"][f"{route} {response.status_code}"] += 1
    if route.startswith("/predict"):
        STATS["latency_sum"] += ms
        STATS["latency_count"] += 1
    response.headers["x-request-id"] = rid
    response.headers["x-process-time-ms"] = f"{ms:.2f}"
    log.info(
        json.dumps(
            {
                "request_id": rid,
                "method": request.method,
                "path": route,
                "status": response.status_code,
                "ms": round(ms, 2),
            }
        )
    )
    return response


def _bundle() -> Bundle:
    return STATE["bundle"]


def _score(loans: list[LoanApplication]) -> list[Prediction]:
    b = _bundle()
    frame = pd.DataFrame([loan.model_dump(exclude={"loan_id"}) for loan in loans])[FEATURES]
    p = b.model.predict_proba(frame)[:, 1]
    ev = expected_values(p, frame["outstanding_balance"].to_numpy(), b.actions)
    names = [a.name for a in b.actions]
    STATS["predictions"] += len(loans)
    out = []
    for i, loan in enumerate(loans):
        values = [
            ActionValue(action=n, expected_net_value=round(float(v), 2)) for n, v in zip(names, ev[i], strict=True)
        ]
        out.append(
            Prediction(
                loan_id=loan.loan_id,
                p_default=round(float(p[i]), 4),
                risk_band=risk_band(p[i]),
                recommended_action=names[int(np.argmax(ev[i]))],
                expected_values=values,
                model_version=b.version,
            )
        )
    return out


@app.get("/health")
def health() -> dict:
    b = _bundle()
    return {"status": "ok" if b else "loading", "model_version": b.version if b else None, "api_version": __version__}


@app.get("/model")
def model_info() -> dict:
    return _bundle().metadata


@app.post("/predict", response_model=Prediction)
def predict(loan: LoanApplication) -> Prediction:
    return _score([loan])[0]


@app.post("/predict/batch", response_model=BatchResponse)
def predict_batch(req: BatchRequest) -> BatchResponse:
    return BatchResponse(predictions=_score(req.loans), model_version=_bundle().version)


@app.get("/metrics", response_class=PlainTextResponse)
def metrics() -> str:
    lines = ["# TYPE loanserve_requests_total counter"]
    lines += [f'loanserve_requests_total{{path="{p}"}} {n}' for p, n in sorted(STATS["requests"].items())]
    lines += ["# TYPE loanserve_errors_total counter"]
    lines += [f'loanserve_errors_total{{route="{r}"}} {n}' for r, n in sorted(STATS["errors"].items())]
    lines += [
        "# TYPE loanserve_predictions_total counter",
        f"loanserve_predictions_total {STATS['predictions']}",
        "# TYPE loanserve_predict_latency_ms summary",
        f"loanserve_predict_latency_ms_sum {STATS['latency_sum']:.3f}",
        f"loanserve_predict_latency_ms_count {STATS['latency_count']}",
    ]
    return "\n".join(lines) + "\n"
