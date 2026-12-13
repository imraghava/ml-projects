"""Export the index for the browser edition (web/).

The browser runs the same algorithms in JavaScript: BM25, query coverage,
reciprocal rank fusion and extractive answering. This module writes what it
needs: the chunks, the exact stopword list used by the Python tokenizer, the
tuned settings and, optionally, precomputed chunk embeddings for hybrid search.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from .ingest import Chunk
from .retrieval import STOP

EMBED_FILE = "embeddings.f32"


def export(
    chunks: list[Chunk],
    out_dir: str | Path,
    embeddings: np.ndarray | None = None,
    model_id: str | None = None,
    min_coverage: float = 0.48,
    browser_model: str | None = None,
) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    config = {
        "k1": 1.5,
        "b": 0.75,
        "k": 5,
        "pool": 50,
        "rrf_k": 60,
        "min_coverage": min_coverage,
        "embedding_model": model_id,
        "browser_model": browser_model,  # transformers.js model that matches `embedding_model`
        "embedding_dim": int(embeddings.shape[1]) if embeddings is not None else None,
        "embedding_file": EMBED_FILE if embeddings is not None else None,
    }
    payload = {"config": config, "stopwords": sorted(STOP), "chunks": [asdict(c) for c in chunks]}
    (out / "index.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    if embeddings is not None:
        np.ascontiguousarray(embeddings, dtype="<f4").tofile(out / EMBED_FILE)
    return config
