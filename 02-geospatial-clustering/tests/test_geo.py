import json

import numpy as np
import pandas as pd
import pytest

from geocluster.data import load_airports
from geocluster.evaluate import dbscan_in_degrees, hub_misassignment, nearest_neighbour_disagreement, run
from geocluster.export_web import export
from geocluster.geo import haversine_km, naive_km, to_latlon, to_xyz
from geocluster.methods import assigned_distances, dbscan_haversine, kmeans_sphere


def test_haversine_matches_known_distance():
    # JFK -> LAX is about 3,983 km great-circle
    assert haversine_km(40.6413, -73.7781, 33.9416, -118.4085) == pytest.approx(3983, abs=15)


def test_naive_distance_overstates_east_west_gaps_far_north():
    lat = 64.0
    assert naive_km(lat, -165, lat, -147) / haversine_km(lat, -165, lat, -147) > 2.0
    assert naive_km(0, 0, 0, 10) / haversine_km(0, 0, 0, 10) == pytest.approx(1.0, abs=0.01)


def test_sphere_round_trip_and_antimeridian():
    lat, lon = np.array([10.0, 64.0, -33.0]), np.array([179.5, -150.0, 151.0])
    back_lat, back_lon = to_latlon(to_xyz(lat, lon))
    assert np.allclose(back_lat, lat) and np.allclose(back_lon, lon)
    # points either side of ±180° are close on the sphere, far apart in raw degrees
    assert haversine_km(0, 179.5, 0, -179.5) < 120 < naive_km(0, 179.5, 0, -179.5)


@pytest.fixture(scope="module")
def airports():
    return load_airports()


def test_airports_loaded(airports):
    assert len(airports) > 3000 and set(airports["region"]) >= {"Alaska", "Contiguous US", "Hawaii"}
    assert airports[["latitude", "longitude"]].notna().all().all()


def test_kmeans_sphere_hubs_are_real_places(airports):
    c = kmeans_sphere(airports, 8)
    assert c.hubs["lat"].between(-90, 90).all() and c.hubs["lon"].between(-180, 180).all()
    d = assigned_distances(airports, c)
    assert (d >= 0).all() and d.mean() < 700


def test_dbscan_haversine_finds_dense_groups_in_km():
    rng = np.random.default_rng(0)
    near = pd.DataFrame({"latitude": 61.2 + rng.normal(0, 0.05, 30), "longitude": -149.9 + rng.normal(0, 0.1, 30)})
    far = pd.DataFrame({"latitude": [40.0, 30.0], "longitude": [-100.0, -90.0]})
    labels = dbscan_haversine(pd.concat([near, far], ignore_index=True), eps_km=40, min_samples=5).labels
    assert (labels[:30] == labels[0]).all() and labels[0] >= 0 and (labels[30:] == -1).all()


def test_flat_degrees_get_neighbours_wrong_mostly_in_alaska(airports):
    nn = nearest_neighbour_disagreement(airports)
    assert nn["Alaska"] > nn["Contiguous US"] > 0


def test_degree_radius_undercounts_alaskan_metros(airports):
    labels = dbscan_haversine(airports, 40, 6).labels
    r = dbscan_in_degrees(airports, labels, 40, 6)
    assert r["Alaska"]["clusters_degrees"] < r["Alaska"]["clusters_haversine"]


def test_hub_misrouting_is_worse_in_alaska(airports):
    r = hub_misassignment(airports, kmeans_sphere(airports, 12).hubs)
    assert r["Alaska"]["misrouted_pct"] > r["Contiguous US"]["misrouted_pct"]


def test_web_export_is_strict_json(tmp_path):
    out = tmp_path / "data.json"
    export(run(tmp_path / "reports"), out)
    data = json.loads(out.read_text())  # would fail on NaN
    assert len(data["airports"]) == len(data["methods"]["sphere"]["labels"])
    assert {"sphere", "naive", "dbscan"} == set(data["methods"])
