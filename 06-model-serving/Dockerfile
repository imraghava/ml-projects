# syntax=docker/dockerfile:1
# Build from the repository root:
#   docker build -f 06-model-serving/Dockerfile -t loan-risk-api .
#   docker run --rm -p 8000:8000 loan-risk-api

# ---- stage 1: build wheels for every dependency, train and package the model ----
FROM python:3.11-slim AS build
ARG MODEL_VERSION=1.0.0
ARG GIT_SHA=unknown
WORKDIR /src
COPY 03-smart-loan-recovery/ 03-smart-loan-recovery/
COPY 06-model-serving/ 06-model-serving/
# One wheelhouse = identical library versions in training and serving
RUN pip install --no-cache-dir --upgrade pip \
 && pip wheel --no-cache-dir --wheel-dir /wheels ./03-smart-loan-recovery ./06-model-serving \
 && pip install --no-cache-dir --no-index --find-links /wheels loanserve
RUN GIT_SHA=${GIT_SHA} loanserve build --out /bundle --version ${MODEL_VERSION} \
 && loanserve verify --dir /bundle

# ---- stage 2: slim runtime, non-root, no compilers, no training libraries ----
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 MODEL_DIR=/app/models/current
RUN useradd --create-home --uid 10001 app
# The wheelhouse is bind-mounted for this step only (BuildKit), so the 350 MB of training-only
# wheels (XGBoost, NCCL) never become an image layer.
RUN --mount=type=bind,from=build,source=/wheels,target=/wheels \
    --mount=type=bind,source=06-model-serving/requirements-runtime.txt,target=/tmp/requirements-runtime.txt \
    pip install --no-cache-dir --no-index --find-links /wheels -r /tmp/requirements-runtime.txt \
 && pip install --no-cache-dir --no-index --no-deps /wheels/loan_recovery-*.whl /wheels/loanserve-*.whl
COPY --from=build --chown=app:app /bundle /app/models/current
USER app
WORKDIR /app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["uvicorn", "loanserve.api:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
