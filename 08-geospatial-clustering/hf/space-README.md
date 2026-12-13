---
title: Airport Hub Clustering
emoji: ✈️
colorFrom: blue
colorTo: green
sdk: static
pinned: false
license: mit
short_description: Why latitude/longitude aren't x/y, on 3,375 US airports
tags:
  - geospatial
  - clustering
  - dbscan
  - kmeans
  - haversine
---

# Where should the hubs go?

An interactive map of 3,375 US airports, clustered three ways:

- **K-means on the sphere** (3-D unit vectors: correct distances, no seam at ±180°)
- **K-means on raw degrees** (the common shortcut)
- **DBSCAN with the haversine metric** (dense metro areas, 40 km radius)

Click two airports to compare the true great-circle distance with the flat-degree
distance. Nome → Fairbanks is 835 km, but flat degrees say 1,956 km (+134%).

Measured with flat degrees, "nearest airport" is wrong for 15% of airports (24% in Alaska),
and a "40 km" density radius finds 1 Alaskan metro cluster instead of 4.

Code, tests and analysis: https://github.com/imraghava/ml-projects/tree/main/08-geospatial-clustering
