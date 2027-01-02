# Results

Written by `node scripts/experiment.mjs` (seed 2027). 150 flowers: 105 for training,
45 held out (15 of each species) and scored once.

## Choosing k (5-fold cross-validation on the 105 training flowers only)

| k | CV accuracy |
|---|---|
| 1 | 93.3% |
| 3 | 94.3% |
| 5 | 95.2% |
| 7 (chosen) | 97.1% |
| 9 | 94.3% |
| 11 | 95.2% |
| 13 | 96.2% |
| 15 | 93.3% |
| 21 | 90.5% |

## Held-out test (45 flowers)

| Method | Right | Accuracy | 95% interval |
|---|---|---|---|
| k-NN, k = 7 (this app) | 44 / 45 | 97.8% | 88.4% to 99.6% |
| Nearest species average | 38 / 45 | 84.4% | 71.2% to 92.3% |
| Always "setosa" (most common) | 15 / 45 | 33.3% | 21.4% to 47.9% |

Confusion (rows = true species, columns = k-NN guess):

| | setosa | versicolor | virginica |
|---|---|---|---|
| setosa | 15 | 0 | 0 |
| versicolor | 0 | 15 | 0 |
| virginica | 0 | 1 | 14 |

Mistakes: virginica guessed as versicolor (petals 5 x 1.5 cm).
