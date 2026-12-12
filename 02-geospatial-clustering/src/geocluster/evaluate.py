"""Measure what the naive approach costs, in real kilometres."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.cluster import DBSCAN  # noqa: E402
from sklearn.metrics import adjusted_rand_score  # noqa: E402
from sklearn.neighbors import BallTree, NearestNeighbors  # noqa: E402

from .data import load_airports  # noqa: E402
from .geo import EARTH_KM, haversine_km, naive_km  # noqa: E402
from .methods import assigned_distances, dbscan_haversine, kmeans_naive, kmeans_sphere  # noqa: E402

PALETTE = [
    "#2563eb",
    "#f59e0b",
    "#16a34a",
    "#ef4444",
    "#8b5cf6",
    "#06b6d4",
    "#ec4899",
    "#84cc16",
    "#f97316",
    "#14b8a6",
    "#6366f1",
    "#a16207",
    "#0ea5e9",
    "#d946ef",
    "#22c55e",
    "#eab308",
]


def hub_stats(d: np.ndarray) -> dict:
    return {
        "mean_km": round(float(d.mean()), 1),
        "p95_km": round(float(np.percentile(d, 95)), 1),
        "max_km": round(float(d.max()), 1),
        "within_300km_pct": round(float((d <= 300).mean() * 100), 1),
    }


def nearest_neighbour_disagreement(df: pd.DataFrame) -> dict:
    """Share of airports whose 'nearest airport' is wrong when distance is measured in raw degrees."""
    deg = df[["latitude", "longitude"]].to_numpy()
    naive_nn = NearestNeighbors(n_neighbors=2).fit(deg).kneighbors(deg, return_distance=False)[:, 1]
    tree = BallTree(np.radians(deg), metric="haversine")
    true_nn = tree.query(np.radians(deg), k=2, return_distance=False)[:, 1]
    wrong = naive_nn != true_nn
    out = {"overall_pct": round(float(wrong.mean() * 100), 1)}
    for region, idx in df.groupby("region").groups.items():
        out[region] = round(float(wrong[np.asarray(list(idx))].mean() * 100), 1)
    return out


def hub_misassignment(df: pd.DataFrame, hubs: pd.DataFrame) -> dict:
    """Route every airport to its 'nearest' hub using flat degrees; how often, and how badly, is that wrong?"""
    lat, lon = df["latitude"].to_numpy()[:, None], df["longitude"].to_numpy()[:, None]
    hl, ho = hubs["lat"].to_numpy()[None], hubs["lon"].to_numpy()[None]
    true, naive = haversine_km(lat, lon, hl, ho), naive_km(lat, lon, hl, ho)
    t_idx, n_idx = true.argmin(1), naive.argmin(1)
    extra = true[np.arange(len(df)), n_idx] - true[np.arange(len(df)), t_idx]
    out = {}
    for region in ("Alaska", "Contiguous US"):
        m = (df["region"] == region).to_numpy()
        wrong = m & (t_idx != n_idx)
        out[region] = {
            "misrouted_pct": round(float(wrong.sum() / m.sum() * 100), 1),
            "max_extra_km": round(float(extra[m].max()), 0),
        }
    return out


def dbscan_in_degrees(df: pd.DataFrame, true_labels: np.ndarray, eps_km: float, min_samples: int) -> dict:
    """The same '40 km' radius expressed in degrees, the usual shortcut."""
    naive = DBSCAN(eps=eps_km / 111.195, min_samples=min_samples).fit(df[["latitude", "longitude"]]).labels_
    out = {"adjusted_rand_vs_haversine": round(float(adjusted_rand_score(true_labels, naive)), 3)}
    for region in ("Alaska", "Contiguous US"):
        m = (df["region"] == region).to_numpy()
        out[region] = {
            "clusters_haversine": len(set(true_labels[m]) - {-1}),
            "clusters_degrees": len(set(naive[m]) - {-1}),
        }
    return out


def distortion_by_latitude(df: pd.DataFrame, n_pairs: int = 40_000, seed: int = 0) -> pd.DataFrame:
    """Naive/true distance ratio for random nearby pairs (true distance 50–800 km), by latitude band."""
    rng = np.random.default_rng(seed)
    i, j = rng.integers(0, len(df), n_pairs), rng.integers(0, len(df), n_pairs)
    lat, lon = df["latitude"].to_numpy(), df["longitude"].to_numpy()
    true = haversine_km(lat[i], lon[i], lat[j], lon[j])
    keep = (true > 50) & (true < 800)
    ratio = naive_km(lat[i], lon[i], lat[j], lon[j])[keep] / true[keep]
    band = (((lat[i] + lat[j]) / 2)[keep] // 5 * 5).astype(int)
    return (
        pd.DataFrame({"band": band, "ratio": ratio})
        .groupby("band")["ratio"]
        .agg(["median", "count"])
        .query("count >= 30")
        .reset_index()
    )


def run(out_dir: str | Path = "reports", k: int = 12, eps_km: float = 40, min_samples: int = 6) -> dict:
    out = Path(out_dir)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    df = load_airports()
    naive, sphere = kmeans_naive(df, k), kmeans_sphere(df, k)
    dn, ds = assigned_distances(df, naive), assigned_distances(df, sphere)
    db = dbscan_haversine(df, eps_km, min_samples)

    by_region = {}
    for region, idx in df.groupby("region").groups.items():
        idx = np.asarray(list(idx))
        by_region[region] = {
            "airports": len(idx),
            "naive_mean_km": round(float(dn[idx].mean()), 1),
            "sphere_mean_km": round(float(ds[idx].mean()), 1),
        }

    metros = []
    for lab in pd.Series(db.labels[db.labels >= 0]).value_counts().index[:10]:
        members = df[db.labels == lab]
        metros.append(
            {
                "label": int(lab),
                "airports": len(members),
                "area": f"{members['city'].mode().iloc[0]}, {members['state'].mode().iloc[0]}",
            }
        )
    distortion = distortion_by_latitude(df)

    summary = {
        "data": {"airports": len(df), **df["region"].value_counts().to_dict()},
        "k": k,
        "hub_placement": {"K-means on raw degrees": hub_stats(dn), "K-means on the sphere": hub_stats(ds)},
        "by_region": by_region,
        "nearest_neighbour_wrong_pct": nearest_neighbour_disagreement(df),
        "distortion_by_latitude": distortion.round(3).to_dict(orient="records"),
        "hub_misrouting_with_flat_distance": hub_misassignment(df, sphere.hubs),
        "dbscan_radius_in_degrees": dbscan_in_degrees(df, db.labels, eps_km, min_samples),
        "dbscan": {
            "eps_km": eps_km,
            "min_samples": min_samples,
            "clusters": int(db.labels.max() + 1),
            "noise_pct": round(float((db.labels < 0).mean() * 100), 1),
            "largest": metros,
        },
    }
    (out / "metrics.json").write_text(json.dumps(summary, indent=2))
    plot_maps(df, naive, sphere, out / "figures" / "hubs_naive_vs_sphere.png")
    plot_distortion(distortion, out / "figures" / "distortion_by_latitude.png")
    plot_dbscan(df, db, out / "figures" / "dbscan_metros.png")
    return {"summary": summary, "df": df, "naive": naive, "sphere": sphere, "dbscan": db}


def _xy(lat, lon):
    lon = np.where(np.asarray(lon) > 0, np.asarray(lon) - 360, lon)  # keep Pacific islands west of Hawaii
    return lon * np.cos(np.radians(38)), np.asarray(lat)


def _map_axes(ax, title):
    ax.set_title(title, loc="left", fontweight="bold", fontsize=11)
    ax.set_aspect("equal")
    ax.axis("off")


def plot_maps(df, naive, sphere, path):
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
    for ax, c, d in (
        (axes[0], naive, assigned_distances(df, naive)),
        (axes[1], sphere, assigned_distances(df, sphere)),
    ):
        x, y = _xy(df["latitude"], df["longitude"])
        ax.scatter(x, y, s=3, c=[PALETTE[label % len(PALETTE)] for label in c.labels], alpha=0.8, linewidths=0)
        hx, hy = _xy(c.hubs["lat"], c.hubs["lon"])
        ax.scatter(hx, hy, s=140, marker="*", c="#111827", edgecolors="white", linewidths=0.8, zorder=3)
        _map_axes(ax, f"{c.name}: mean {d.mean():.0f} km, p95 {np.percentile(d, 95):.0f} km to hub")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_distortion(dist: pd.DataFrame, path):
    fig, ax = plt.subplots(figsize=(7.5, 4))
    ax.bar(dist["band"] + 2.5, dist["median"], width=4.2, color="#2563eb")
    ax.axhline(1, color="#111827", lw=1)
    for b, m in zip(dist["band"], dist["median"], strict=True):
        ax.text(b + 2.5, m + 0.03, f"{m:.2f}×", ha="center", fontsize=8)
    ax.set_xlabel("latitude band (°N)")
    ax.set_ylabel("naive ÷ true distance (median)")
    ax.set_title(
        "Treating degrees as flat x/y overstates distances, worst in Alaska", loc="left", fontweight="bold", fontsize=11
    )
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_dbscan(df, db, path):
    fig, ax = plt.subplots(figsize=(10, 5.4))
    x, y = _xy(df["latitude"], df["longitude"])
    noise = db.labels < 0
    ax.scatter(x[noise], y[noise], s=2, c="#d1d5db", linewidths=0, label="isolated airports (noise)")
    ax.scatter(
        x[~noise], y[~noise], s=5, c=[PALETTE[label % len(PALETTE)] for label in db.labels[~noise]], linewidths=0
    )
    _map_axes(ax, f"{db.name}: {db.labels.max() + 1} dense metro clusters, {noise.mean():.0%} isolated")
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


__all__ = ["run", "EARTH_KM"]
