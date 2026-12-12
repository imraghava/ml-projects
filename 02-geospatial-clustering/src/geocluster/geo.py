"""Spherical geometry helpers."""

from __future__ import annotations

import numpy as np

EARTH_KM = 6371.0088


def haversine_km(lat1, lon1, lat2, lon2) -> np.ndarray:
    """Great-circle distance in km (vectorised; degrees in)."""
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dphi, dlmb = p2 - p1, np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dphi / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dlmb / 2) ** 2
    return 2 * EARTH_KM * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def naive_km(lat1, lon1, lat2, lon2) -> np.ndarray:
    """What you get by treating degrees as flat x/y (1° ≈ 111 km everywhere). Wrong, but common."""
    return 111.195 * np.hypot(np.asarray(lat2) - lat1, np.asarray(lon2) - lon1)


def to_xyz(lat, lon) -> np.ndarray:
    """Unit vectors on the sphere: Euclidean distance here is monotonic in great-circle distance."""
    phi, lmb = np.radians(lat), np.radians(lon)
    return np.column_stack([np.cos(phi) * np.cos(lmb), np.cos(phi) * np.sin(lmb), np.sin(phi)])


def to_latlon(xyz: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    xyz = xyz / np.linalg.norm(xyz, axis=1, keepdims=True)
    return np.degrees(np.arcsin(xyz[:, 2])), np.degrees(np.arctan2(xyz[:, 1], xyz[:, 0]))
