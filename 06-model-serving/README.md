# Loan Risk API: Packaging (08) + Serving (06)

**Turns the model from [project 03](../03-smart-loan-recovery) into a production service: a versioned, checksummed model bundle, a validated FastAPI service, and a slim, non-root Docker image that CI builds, smoke-tests and publishes.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688) ![Docker](https://img.shields.io/badge/Docker-multi--stage-2496ED) ![tests](https://img.shields.io/badge/tests-11%20passing-brightgreen)

## 🎬 Demo

[![Demo video](demo/demo.gif)](demo/demo.mp4)

▶️ **[Watch the video (MP4)](demo/demo.mp4)**

## ▶️ Try it yourself

**Option A: Docker (one command after the build)**

```bash
git clone https://github.com/imraghava/ml-projects.git && cd ml-projects
docker build -f 06-model-serving/Dockerfile -t loan-risk-api .     # builds wheels, trains, packages
docker run --rm -p 8000:8000 loan-risk-api
```

Or pull the image CI publishes on every push to `main`: `docker run --rm -p 8000:8000 ghcr.io/imraghava/loan-risk-api:latest`. If it isn't public yet, open the package on GitHub → **Package settings → Change visibility → Public**.

**Option B: Python**

```bash
pip install -e 03-smart-loan-recovery -e "06-model-serving[dev]"
cd 06-model-serving
loanserve build            # train + write models/current (model.joblib + metadata.json with SHA-256)
loanserve verify           # checksum check
loanserve serve            # http://localhost:8000/docs  ← interactive API docs
pytest -q                  # 11 tests
```

**Then try it:** open **http://localhost:8000/docs**, expand `POST /predict`, click **Try it out → Execute** (an example loan is prefilled). Or use curl:

```bash
curl -X POST localhost:8000/predict -H 'content-type: application/json' -d '{
  "loan_id":"L-1001","loan_amount":25000,"outstanding_balance":18400,"interest_rate":0.14,"term_months":48,
  "annual_income":62000,"debt_to_income":0.41,"credit_score":640,"employment_years":3.5,"missed_payments_12m":2,
  "days_past_due":45,"collateral_value":0,"num_open_accounts":4,"months_on_book":14,
  "loan_type":"personal","employment_type":"salaried","region":"south","channel":"online"}'
```

```json
{"loan_id": "L-1001", "p_default": 0.1303, "risk_band": "medium", "recommended_action": "field_visit",
 "expected_values": [{"action": "no_action", "expected_net_value": 119.89}, …,
                     {"action": "field_visit", "expected_net_value": 1066.89}, …], "model_version": "1.0.0"}
```

---

## In one minute (for non-technical readers)

A model in a notebook can't be used by the rest of the company. This project turns it into a **web service**: other systems send a loan's details and get back the risk of default and the most cost-effective collection action, in milliseconds.

It's built the way production teams need it:

- **Traceable:** every answer says which model version produced it, and each version records its accuracy, training data and exact library versions.
- **Tamper-proof:** the model file carries a fingerprint (SHA-256). If the file is corrupted or swapped, the service refuses to start.
- **Safe input handling:** bad data, such as a credit score of 999 or an unknown region, is rejected with a clear error instead of producing a nonsense prediction.
- **Automated:** every code change is packaged, containerised and tested by GitHub Actions, then published as a ready-to-run image.

## Architecture

```mermaid
flowchart LR
    subgraph Packaging["Project 08 · packaging"]
        A[Source: projects 03 + 06] --> B[Wheelhouse<br/>all deps, pinned by build]
        B --> C[Train champion]
        C --> D[Bundle<br/>model.joblib + metadata.json<br/>SHA-256, metrics, schema, versions]
    end
    subgraph Serving["Project 06 · serving"]
        D --> E[Slim runtime image<br/>non-root · no XGBoost · healthcheck]
        E --> F[FastAPI<br/>Pydantic validation]
        F --> G["/predict · /predict/batch<br/>/health · /model · /metrics"]
    end
    H[GitHub Actions] -.build · smoke-test · benchmark.-> E
    H -.push.-> I[(ghcr.io/imraghava/<br/>loan-risk-api)]
```

## Project 08: packaging the model

- **Wheels:** both projects are installable packages (`pyproject.toml`, console scripts). The Docker build runs `pip wheel` once into a **wheelhouse**, so training and serving use byte-identical library versions.
- **Versioned bundle:** `loanserve build` writes `model.joblib` plus `metadata.json`, containing the version, git SHA, build time, training-data summary, hold-out metrics (ROC-AUC 0.847, PR-AUC 0.502, Brier 0.066), the input schema with observed ranges and categories, the collection-action costs, library versions and the **SHA-256** of the model file.
- **Integrity check:** `load()` recomputes the hash and raises `BundleIntegrityError` on a mismatch, and `loanserve verify` runs the same check. A test appends bytes to the model and asserts the service refuses it.
- **Training-only libraries stay out of serving:** XGBoost is imported only inside `build()`. The runtime image installs only `requirements-runtime.txt` plus the two project wheels (`--no-deps`), and the 350 MB wheelhouse is **bind-mounted**, never copied, so it adds nothing to the image. I rehearsed this flow in clean virtual environments: the serving environment imports no XGBoost and serves the bundle.

## Project 06: serving the model

| Endpoint | Purpose |
|---|---|
| `GET /health` | liveness and the loaded model version (also the Docker `HEALTHCHECK`) |
| `GET /model` | full bundle metadata, for auditors and dashboards |
| `POST /predict` | one loan → `p_default`, `risk_band`, `recommended_action`, expected net value of every action |
| `POST /predict/batch` | up to 1,000 loans per call |
| `GET /metrics` | Prometheus counters: requests, errors, predictions, latency |

- **Validation** (Pydantic v2): ranges on every number, enums for categories, unknown fields rejected, plus cross-field rules (`months_on_book ≤ term_months`). Bad input gets a 422 that names the field.
- **Observability:** each response carries `x-request-id` and `x-process-time-ms`, and every request is logged as one JSON line.
- **Container hardening:** multi-stage build, non-root user (uid 10001), no compilers or training libraries in the runtime image, a `HEALTHCHECK`, and 2 uvicorn workers.

### Latency (measured, 2 workers on a 2-core sandbox)

| Workload | p50 | p95 | p99 | Throughput |
|---|---:|---:|---:|---:|
| Single loan, 8 concurrent clients | 68 ms | 92 ms | 110 ms | 116 requests/s |
| Batch of 100 loans, 4 concurrent clients | 72 ms | 84 ms | 92 ms | **~5,600 loans/s** |

A 100-loan batch takes about the same time as a single loan, because per-request overhead (HTTP, validation, building a DataFrame) dominates a model this small. **Batching gives ~48× throughput**, so bulk callers such as a nightly collections run should use `/predict/batch`. CI reruns `bench.py` against the real container on every build.

## CI/CD (`.github/workflows/serving.yml`)

1. **package:** build both wheels, train and verify a bundle versioned `1.0.<run number>`, and upload them as workflow artifacts.
2. **docker:** build the image, run it, wait for `/health`, call `/model` and `/predict`, assert that invalid input returns **422** and that the container runs as **non-root**, then run the benchmark.
3. **publish (main only):** push `ghcr.io/imraghava/loan-risk-api:latest` and `:<git sha>`.

## Project structure

```
06-model-serving/
├── src/loanserve/
│   ├── bundle.py       # build / load versioned bundles, SHA-256 integrity check
│   ├── schema.py       # Pydantic request/response models with validation rules
│   ├── api.py          # FastAPI app, middleware (request id, timing, JSON logs), /metrics
│   └── cli.py          # loanserve build | verify | serve
├── Dockerfile          # multi-stage: wheelhouse + training → slim non-root runtime
├── requirements-runtime.txt
├── bench.py            # concurrent latency benchmark
├── docs/benchmark.json
└── tests/              # 11 tests: bundle, tamper detection, endpoints, validation, metrics
```

## Limitations and next steps

- `/metrics` counters are per worker process. In production, use `prometheus_client` multiprocess mode or a sidecar.
- The bundle lives inside the image. With frequent retraining, load it from a model registry such as MLflow or S3, keyed by version (see project 07).
- There's no authentication. Put the API behind a gateway with API keys or OAuth in production.

**Tech:** Python, FastAPI, Pydantic v2, uvicorn, scikit-learn, joblib, Docker (multi-stage, BuildKit mounts), GitHub Actions, GitHub Container Registry, pytest, httpx.
