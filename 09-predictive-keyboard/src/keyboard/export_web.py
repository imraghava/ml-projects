"""Compact suggestion tables for the browser keyboard (word indices instead of strings)."""

from __future__ import annotations

import json
from pathlib import Path


def export(tables: dict, out_path: str | Path) -> int:
    vocab = tables["vocab_by_freq"]
    idx = {w: i for i, w in enumerate(vocab)}
    enc = lambda ws: [idx[w] for w in ws]  # noqa: E731
    payload = {
        "vocab": vocab,
        "tri": {k: enc(v) for k, v in tables["tri"].items()},
        "bi": {k: enc(v) for k, v in tables["bi"].items()},
        "uni": enc(tables["uni"]),
    }
    text = json.dumps(payload, separators=(",", ":"))
    Path(out_path).write_text(text)
    return len(text)
