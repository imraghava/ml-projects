"""Clustering methods: the naive one, and two correct ones."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN, KMeans

from .geo import EARTH_KM, haversine_km, to_latlon, to_xyz


@dataclass
class Clustering:
    name: str
    labels: np.ndarray  # -1 = noise (DBSCAN)
    hubs: pd.DataFrame | None  # columns lat, lon (one row per cluster), for hub-placement methods


def kmeans_naive(df: pd.DataFrame, k: int, seed: int = 0) -> Clustering:
    """K-means on raw (latitude, longitude) degrees: treats a degree of longitude as equal everywhere."""
    X = df[["latitude", "longitude"]].to_numpy()
    km = KMeans(k, n_init=10, random_state=seed).fit(X)
    hubs = pd.DataFrame(km.cluster_centers_, columns=["lat", "lon"])
    return Clustering("K-means on raw degrees", km.labels_, hubs)


def kmeans_sphere(df: pd.DataFrame, k: int, seed: int = 0) -> Clustering:
    """K-means on 3-D unit vectors: Euclidean distance there is a monotone function of great-circle
    distance, so there is no latitude distortion and no seam at ±180°. Centroids are projected back
    onto the sphere to give real hub locations."""
    X = to_xyz(df["latitude"].to_numpy(), df["longitude"].to_numpy())
    km = KMeans(k, n_init=10, random_state=seed).fit(X)
    lat, lon = to_latlon(km.cluster_centers_)
    return Clustering("K-means on the sphere", km.labels_, pd.DataFrame({"lat": lat, "lon": lon}))


def dbscan_haversine(df: pd.DataFrame, eps_km: float = 40, min_samples: int = 6) -> Clustering:
    """Density clusters (metro areas) with the haversine metric; isolated airports become noise."""
    X = np.radians(df[["latitude", "longitude"]].to_numpy())
    db = DBSCAN(eps=eps_km / EARTH_KM, min_samples=min_samples, metric="haversine", algorithm="ball_tree").fit(X)
    return Clustering(f"DBSCAN (haversine, {eps_km:g} km)", db.labels_, None)


def assigned_distances(df: pd.DataFrame, c: Clustering) -> np.ndarray:
    """True (great-circle) km from each airport to the hub of the cluster it was assigned to."""
    hub = c.hubs.iloc[c.labels]
    return haversine_km(
        df["latitude"].to_numpy(), df["longitude"].to_numpy(), hub["lat"].to_numpy(), hub["lon"].to_numpy()
    )
