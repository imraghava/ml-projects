"""Render demo.mp4 / demo.gif for project 08. Run after `geocluster run` and the web screenshots."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GRAY, GREEN, RED, SKY, bars_scene, bullets_scene, chips_scene, figure_scene, main, outro_scene,
    stats_scene, title_scene,
)

M = json.load(open(os.path.join(HERE, "..", "reports", "metrics.json")))
FIG = os.path.join(HERE, "..", "reports", "figures")
DOCS = os.path.join(HERE, "..", "docs")
dist = {d["band"]: d["median"] for d in M["distortion_by_latitude"]}
nn = M["nearest_neighbour_wrong_pct"]
mis = M["hub_misrouting_with_flat_distance"]
deg = M["dbscan_radius_in_degrees"]

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 08  ·  GEOSPATIAL ML", "Where Should the Hubs Go?",
                             ["3,375 real US airports, clustered correctly,",
                              "and what breaks when lat/long are treated as x/y."]), 5),
    ("02_problem", bullets_scene("THE PROBLEM", "The Earth isn't flat; a lot of code assumes it is", [
        ("1° of longitude = 111 km at the equator, ~54 km in central Alaska", AMBER),
        ("Euclidean distance on (lat, lon) overstates east–west gaps", RED),
        ("k-means, DBSCAN and nearest-neighbour all depend on distance", AMBER),
        ("Points either side of ±180° look 360° apart in raw degrees", RED),
    ], "So: measure the damage, in kilometres, on real data."), 7),
    ("03_distortion", bars_scene("DISTORTION", "Flat degrees ÷ true distance", "Median for nearby airport pairs",
                                 [("25–30°N (Florida)", dist[25], GRAY), ("35–40°N", dist[35], GRAY),
                                  ("40–45°N", dist[40], SKY), ("45–50°N", dist[45], SKY),
                                  ("60–65°N (Alaska)", dist[60], RED)],
                                 lambda v: f"{v:.2f}×", 1.9,
                                 ("+134%", "Nome → Fairbanks: 835 km true,", "1,956 km in flat degrees")), 7),
    ("04_map", figure_scene("LIVE MAP · HUGGING FACE", "Hubs placed on the sphere",
                            [os.path.join(DOCS, "web-map-crop.png")],
                            "Hover any airport · click two to compare true vs. flat distance", 445), 7),
    ("05_dbscan", figure_scene("DBSCAN · HAVERSINE · 40 KM", "Dense metro areas, real kilometres",
                               [os.path.join(FIG, "dbscan_metros.png")],
                               "57 metro clusters: New York 73 · Columbus 61 · Chicago 44 · Boston area 43",
                               430), 7),
    ("06_stats", stats_scene("WHAT BREAKS WITH FLAT DEGREES", "Measured on the real data", [
        (f"{nn['overall_pct']}%", "wrong 'nearest airport'\n(all airports)", AMBER),
        (f"{nn['Alaska']}%", "wrong 'nearest airport'\nin Alaska", RED),
        (f"{mis['Alaska']['misrouted_pct']}%", "Alaskan airports routed\nto the wrong hub", RED),
        (f"{deg['Alaska']['clusters_degrees']} vs {deg['Alaska']['clusters_haversine']}", "Alaskan metro clusters\n(degrees vs. km)", AMBER),
    ], "Honest finding: 12-hub placement is robust in the lower 48. Distance-based steps are not."), 8),
    ("07_hubs", figure_scene("HUB PLACEMENT (K = 12)", "Raw degrees vs. on the sphere",
                             [os.path.join(FIG, "hubs_naive_vs_sphere.png")],
                             "Raw degrees: Pacific territories average 1,510 km to their hub; on the sphere, 394 km",
                             400), 7),
    ("08_stack", chips_scene("TECH", "How it's built", [
        ("Python", BLUE), ("scikit-learn", BLUE), ("BallTree · haversine", BLUE), ("DBSCAN", BLUE),
        ("K-means on unit sphere", GREEN), ("Great-circle math", GREEN), ("Antimeridian-safe", GREEN),
        ("Real airport data", GREEN), ("Canvas map, no deps", AMBER), ("Hugging Face Space", AMBER),
        ("pytest · 10 tests", AMBER), ("GitHub Actions deploy", AMBER),
    ], ["Unit vectors make k-means geometry-correct without changing the algorithm",
        "Radii in kilometres, not degrees, so DBSCAN means the same thing everywhere",
        "Interactive map is a free static Space, deployed by CI"]), 7),
    ("09_outro", outro_scene([
        "cd ml-projects/08-geospatial-clustering && pip install -e .",
        "geocluster run && geocluster export-web",
        "python -m http.server -d web 8000",
    ], [("huggingface.co/spaces/imraghava/airport-hub-clustering", AMBER),
        ("github.com/imraghava/ml-projects/tree/main/08-geospatial-clustering", BLUE)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "Where Should the Hubs Go?")
