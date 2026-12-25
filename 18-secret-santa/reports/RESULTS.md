# Results (written by train/train.R)

## Counting valid draws: 1500 held-out simulated groups of 4-16 people

Error in bits: |log2(estimated count) - log2(true count)|. 1 bit = off by a factor of 2.

| Method | Mean error (bits) | Median | 90th percentile | Within 1 bit |
|---|---|---|---|---|
| Poisson estimate | 0.76 | 0.32 | 1.87 | 80.0% |
| Row-product estimate | 0.24 | 0.14 | 0.48 | 96.3% |
| **Learned model** | 0.13 | 0.06 | 0.34 | 98.7% |

## Bigger groups it never saw: 150 groups of 19-20 people

| Method | Mean error (bits) | Median | 90th percentile | Within 1 bit |
|---|---|---|---|---|
| Poisson estimate | 0.55 | 0.13 | 0.68 | 90.0% |
| Row-product estimate | 0.05 | 0.04 | 0.08 | 100.0% |
| **Learned model** | 0.03 | 0.01 | 0.06 | 100.0% |

## Big groups (20-40 people): vs a Monte Carlo estimate from 50,000 random shuffles

51 of 60 groups had at least 50 valid shuffles (the others are too constrained to measure this way).

| Method | Mean error (bits) |
|---|---|
| Poisson estimate | 0.08 |
| Row-product estimate | 0.04 |
| **Learned model** | 0.02 |

## Fairness: 40 held-out groups of 5-9 people, 2,000 draws each

Largest gap between how often a giver got a recipient and the true fair chance (percentage points).

| Method | Mean largest gap | Worst group | Groups with a gap over 5 points |
|---|---|---|---|
| Paper hat (redraw if invalid, restart if stuck) | 10.2 | 21.4 | 97.5% |
| **This app, exact sampler (up to 18 people)** | 2.0 | 3.0 | 0.0% |
| Swap chain (fallback for big, tightly constrained groups) | 2.9 | 33.3 | 2.5% |

The exact sampler is uniform by construction; its gap is sampling noise from 2,000 draws.

## The app's sample group (8 people, 3 couples, 2 last-year rules)

4,528 valid draws (12.1 bits). Over 20,000 paper-hat draws, Grace gave to Farid 22.9% of the time; the fair chance is 16.4%.
