---
title: City Route Planner
emoji: 🗺️
colorFrom: blue
colorTo: green
sdk: static
pinned: false
license: mit
short_description: A* vs Dijkstra (and a learned A*) on Chicago's real streets
tags:
  - cpp
  - webassembly
  - emscripten
  - a-star
  - shortest-path
  - learned-heuristic
---

# 🗺️ City Route Planner

Race four route searches across 35,172 real Chicago intersections (the City of Chicago's street centerlines): Dijkstra,
A* with the classic straight-line guess, A* with a guess learned by least squares from 40,000 exact travel times, and
A* with landmarks. Watch how much of the city each one has to explore. All of it is C++, compiled to WebAssembly with
Emscripten, running in your browser; nothing you do leaves it. Install it on your phone: **Add to Home Screen**.

Source code, tests and results: [github.com/imraghava/ml-projects/tree/main/26-route-planner](https://github.com/imraghava/ml-projects/tree/main/26-route-planner)
