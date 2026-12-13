# Geospatial Clustering: Why Latitude/Longitude Aren't x/y

**3,375 real US airports clustered three ways: hub placement with k-means, metro detection with DBSCAN. It measures, in kilometres, what breaks when you treat coordinates as flat numbers. It comes with an interactive map that runs in your browser.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![scikit-learn](https://img.shields.io/badge/scikit--learn-KMeans%20%C2%B7%20DBSCAN%20%C2%B7%20BallTree-orange) ![tests](https://img.shields.io/badge/tests-10%20passing-brightgreen) [![Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97%20Live%20map-Hugging%20Face-yellow)](https://huggingface.co/spaces/imraghava/airport-hub-clustering)

## 🎬 Demo

[![Demo video](demo/demo.gif)](demo/demo.mp4)

▶️ **[Watch the video (MP4)](demo/demo.mp4)** · 🤗 **[Open the live map on Hugging Face](https://huggingface.co/spaces/imraghava/airport-hub-clustering)**

## ▶️ Try it yourself

**In the browser:** open the [live map](https://huggingface.co/spaces/imraghava/airport-hub-clustering), switch between the three methods, hover airports, and **click two airports** to compare true and flat distances. Try Nome (far west Alaska) and Fairbanks.

**Locally (1 minute):**

```bash
git clone https://github.com/imraghava/ml-projects.git && cd ml-projects/08-geospatial-clustering
pip install -e ".[dev]"
geocluster run                              # metrics + charts into reports/
geocluster export-web                       # builds web/data.json
python -m http.server -d web 8000           # open http://localhost:8000
pytest -q                                   # 10 tests
```

---

## In one minute (for non-technical readers)

Maps are flat but the Earth isn't. A degree of longitude is **111 km at the equator but only ~54 km in central Alaska**. Plenty of real code still computes distance as if latitude and longitude were ordinary x/y numbers.

I clustered every US airport into service regions and metro areas, then measured what that shortcut costs:

| What goes wrong with flat-degree distance | Result |
|---|---|
| Nome → Fairbanks, Alaska | **835 km** true vs **1,956 km** flat (**+134%**) |
| "Nearest airport" lookups that come out wrong | **15.3%** of all airports, **24%** in Alaska |
| Airports routed to the wrong hub (same hubs, flat distance) | **6.8%** in Alaska (up to 417 km out of the way), 2.7% in the lower 48 |
| Dense metro areas found with a "40 km" radius in degrees | **1** in Alaska instead of **4**; 42 instead of 52 in the lower 48 |

**And an honest finding:** placing 12 hubs with k-means is surprisingly robust in the lower 48. Both versions average ~396 km to a hub. The damage shows up in the distance-based steps built on top: routing, nearest neighbours and radius searches.

![Live map](docs/web-hubs.png)

## Methods

| Method | How distance is measured | Used for |
|---|---|---|
| K-means on raw degrees | Euclidean on (lat, lon): **wrong** | the common shortcut, as a baseline |
| **K-means on the sphere** | Euclidean on 3-D unit vectors, which is monotone in great-circle distance; centroids projected back onto the sphere | hub placement |
| **DBSCAN, haversine metric** | great-circle radius in km (`eps = 40 km / Earth radius`, BallTree) | dense metro areas; isolated airports become noise |

**Why unit vectors?** K-means needs Euclidean geometry. Converting each point to (x, y, z) on the unit sphere makes straight-line distance a monotonic function of great-circle distance, with no latitude distortion and no seam at ±180°, while keeping k-means fast.

## Results

### Distortion grows with latitude

![Distortion by latitude](reports/figures/distortion_by_latitude.png)

The median overstatement for nearby airport pairs is 1.07× at 25°N, 1.21× at 40°N, 1.32× at 45°N and **1.69× at 60°N**.

### Hub placement (k = 12)

![Hubs](reports/figures/hubs_naive_vs_sphere.png)

| Metric | Raw degrees | On the sphere |
|---|---:|---:|
| Mean true distance to hub | 398 km | 396 km |
| Max distance to hub | 2,357 km | **1,823 km** |
| Pacific territories, mean distance to hub | 1,510 km | **394 km** |
| Hubs placed in Alaska | 2 | 1 |

Stretched longitudes make Alaska *look* twice as wide, so the naive version spends an extra hub there. That improves Alaska's average at the expense of the Pacific territories, which end up 1,500 km from their hub on average.

### Metro areas (DBSCAN, 40 km, ≥ 6 airports)

![DBSCAN](reports/figures/dbscan_metros.png)

DBSCAN finds 57 metro clusters, led by New York (73 airports), Columbus OH (61), Chicago (44) and the Boston area (43). 78% of airports are isolated (noise), which is the correct answer for a sparse network. The same radius in degrees agrees with the haversine version at only ARI 0.68.

## Project structure

```
08-geospatial-clustering/
├── src/geocluster/
│   ├── geo.py         # haversine, flat-degree distance, unit-sphere conversions
│   ├── methods.py     # k-means (raw / sphere), DBSCAN haversine, distance to hub
│   ├── evaluate.py    # neighbour errors, hub misrouting, radius test, distortion, charts
│   ├── export_web.py  # compact strict JSON for the map
│   └── cli.py         # geocluster run | export-web
├── web/               # dependency-free canvas map (the Hugging Face Space)
├── tests/             # 10 tests: known distances, antimeridian, DBSCAN, export
└── reports/           # metrics.json + charts
```

**Tech:** Python, scikit-learn (KMeans, DBSCAN, BallTree with the haversine metric, NearestNeighbors), NumPy, pandas, matplotlib, vanilla JavaScript + Canvas, Hugging Face static Space via GitHub Actions, pytest.

**Data:** `airports` from the [vega_datasets](https://github.com/altair-viz/vega_datasets) package (3,376 records; one stray non-US record removed).
