"""Latency benchmark against a running server: python bench.py [base_url]"""

import json
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
LOAN = {"loan_id": "bench", "loan_amount": 25000, "outstanding_balance": 18400, "interest_rate": 0.14,
        "term_months": 48, "annual_income": 62000, "debt_to_income": 0.41, "credit_score": 640,
        "employment_years": 3.5, "missed_payments_12m": 2, "days_past_due": 45, "collateral_value": 0,
        "num_open_accounts": 4, "months_on_book": 14, "loan_type": "personal", "employment_type": "salaried",
        "region": "south", "channel": "online"}


def run(path: str, payload: dict, n: int, concurrency: int) -> dict:
    with httpx.Client(base_url=BASE, timeout=10) as client:
        client.post(path, json=payload)  # warm-up

        def one(_):
            t = time.perf_counter()
            r = client.post(path, json=payload)
            r.raise_for_status()
            return (time.perf_counter() - t) * 1000

        start = time.perf_counter()
        with ThreadPoolExecutor(concurrency) as pool:
            lat = sorted(pool.map(one, range(n)))
        wall = time.perf_counter() - start
    q = statistics.quantiles(lat, n=100)
    return {"requests": n, "concurrency": concurrency, "p50_ms": round(q[49], 1), "p95_ms": round(q[94], 1),
            "p99_ms": round(q[98], 1), "requests_per_s": round(n / wall, 1)}


if __name__ == "__main__":
    out = {"single_loan": run("/predict", LOAN, 600, 8),
           "batch_100_loans": run("/predict/batch", {"loans": [LOAN] * 100}, 120, 4)}
    print(json.dumps(out, indent=2))
