"""Compact JSON for the browser map (web/)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .methods import assigned_distances


def export(result: dict, out_path: str | Path) -> None:
    df, s = result["df"], result["summary"]
    df = df.assign(city=df["city"].fillna(""), name=df["name"].fillna(""))  # JSON has no NaN
    methods = {}
    for key, c in (("naive", result["naive"]), ("sphere", result["sphere"])):
        d = assigned_distances(df, c)
        methods[key] = {
            "name": c.name,
            "labels": c.labels.tolist(),
            "dist_km": np.round(d).astype(int).tolist(),
            "hubs": c.hubs.round(3).values.tolist(),
            "stats": s["hub_placement"][c.name],
        }
    methods["dbscan"] = {
        "name": result["dbscan"].name,
        "labels": result["dbscan"].labels.tolist(),
        "stats": {k: s["dbscan"][k] for k in ("clusters", "noise_pct")},
    }
    payload = {
        "airports": [
            [r.iata, r.name, r.city, r.state, round(r.latitude, 4), round(r.longitude, 4)] for r in df.itertuples()
        ],
        "methods": methods,
        "nearest_neighbour_wrong_pct": s["nearest_neighbour_wrong_pct"],
        "by_region": s["by_region"],
    }
    Path(out_path).write_text(json.dumps(payload, separators=(",", ":"), ensure_ascii=False, allow_nan=False))
