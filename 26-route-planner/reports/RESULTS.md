# Results

Written by `train/train.cpp` (35172 intersections, 88566 one-way street edges of Chicago). Times in milliseconds are from one native run on my machine and change from machine to machine; everything else is exact and re-checked by CI.

## Held-out test: 1000 random trips (destinations never used in training or validation)

| Method | Nodes explored (mean) | Median | vs Dijkstra | Fastest route found | Mean extra time | Worst extra time | ms per trip (native) |
|---|---|---|---|---|---|---|---|
| Dijkstra | 17594 | 17670 | 100.0% | 100.0% | 0.00% | 0.0% | 2.07 |
| A* straight line | 8430 | 6368 | 47.9% | 100.0% | 0.00% | 0.0% | 1.09 |
| A* learned | 3083 | 2152 | 17.5% | 78.8% | 0.86% | 22.0% | 0.39 |
| A* landmarks (ALT) | 1614 | 1102 | 9.2% | 100.0% | 0.00% | 0.0% | 0.30 |

Learned heuristic: straight line, safety factor 0.95 (chosen on validation: fewest nodes explored with mean extra time at most 1%).

## By trip length (straight line), nodes explored (mean) and mean extra time

| Trips | n | Dijkstra | A* straight line | A* learned | A* landmarks |
|---|---|---|---|---|---|
| under 3 km | 55 | 1042 | 407 | 252 (+0.00%) | 123 |
| 3 to 10 km | 317 | 7994 | 2973 | 1480 (+0.42%) | 744 |
| over 10 km | 628 | 23889 | 11888 | 4140 (+1.15%) | 2183 |

## The model's guesses on 10000 held-out (place, destination) pairs

| Estimate of the time left | Mean error | Too high (could cost the fastest route) |
|---|---|---|
| Straight line at expressway speed (classic A*) | 484 s | 0.0% |
| Learned (least squares) | 194 s | 31.8% |
| Learned x safety factor 0.95 (what A* uses) | 200 s | 25.6% |

Mean true time left: 1084 s.

## Validation: every feature set and safety factor (300 trips)

| Features | Safety factor | Nodes explored | Mean extra time | Fastest route found |
|---|---|---|---|---|
| straight line | 0.50 | 9384 | 0.00% | 100.0% |
| straight line | 0.60 | 7622 | 0.00% | 100.0% |
| straight line | 0.70 | 5809 | 0.04% | 95.3% |
| straight line | 0.80 | 4344 | 0.20% | 90.3% |
| straight line | 0.85 | 3755 | 0.23% | 89.0% |
| straight line | 0.90 | 3264 | 0.34% | 87.3% |
| **straight line** | 0.95 | 2870 | 0.56% | 81.7% |
| straight line | 1.00 | 2511 | 1.08% | 77.3% |
| straight line | 1.05 | 2192 | 1.61% | 71.7% |
| straight line | 1.10 | 1938 | 2.78% | 61.7% |
| straight line | 1.20 | 1606 | 5.50% | 47.7% |
| straight line + grid (Manhattan) distance | 0.50 | 9366 | 0.00% | 100.0% |
| straight line + grid (Manhattan) distance | 0.60 | 7599 | 0.00% | 100.0% |
| straight line + grid (Manhattan) distance | 0.70 | 5796 | 0.03% | 96.0% |
| straight line + grid (Manhattan) distance | 0.80 | 4342 | 0.19% | 90.7% |
| straight line + grid (Manhattan) distance | 0.85 | 3740 | 0.23% | 89.0% |
| straight line + grid (Manhattan) distance | 0.90 | 3246 | 0.36% | 87.0% |
| straight line + grid (Manhattan) distance | 0.95 | 2872 | 0.66% | 80.7% |
| straight line + grid (Manhattan) distance | 1.00 | 2497 | 1.08% | 77.3% |
| straight line + grid (Manhattan) distance | 1.05 | 2184 | 1.60% | 71.7% |
| straight line + grid (Manhattan) distance | 1.10 | 1920 | 2.51% | 65.0% |
| straight line + grid (Manhattan) distance | 1.20 | 1586 | 5.19% | 49.7% |
| straight line + grid distance + expressway access | 0.50 | 8156 | 0.00% | 100.0% |
| straight line + grid distance + expressway access | 0.60 | 6229 | 0.01% | 96.0% |
| straight line + grid distance + expressway access | 0.70 | 4519 | 0.15% | 85.0% |
| straight line + grid distance + expressway access | 0.80 | 3242 | 1.01% | 58.3% |
| straight line + grid distance + expressway access | 0.85 | 2695 | 1.65% | 49.0% |
| straight line + grid distance + expressway access | 0.90 | 2239 | 2.03% | 42.3% |
| straight line + grid distance + expressway access | 0.95 | 1875 | 2.47% | 36.7% |
| straight line + grid distance + expressway access | 1.00 | 1588 | 3.03% | 31.0% |
| straight line + grid distance + expressway access | 1.05 | 1386 | 3.59% | 27.7% |
| straight line + grid distance + expressway access | 1.10 | 1241 | 4.07% | 24.7% |
| straight line + grid distance + expressway access | 1.20 | 1016 | 5.45% | 20.3% |

Validation baselines: Dijkstra 16799, A* straight line 7814, A* landmarks 1671 nodes.
