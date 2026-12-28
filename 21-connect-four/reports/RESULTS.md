# Results (written by train/train.lua)

Training: 70151 positions from 3000 self-play games (depth-3 hand-written search, 15% random moves). L2 penalty 0.01 chosen on validation games.

| L2 penalty | Validation log loss (bits) |
|---|---|
| 0.01 | 0.8955 |
| 0.1 | 0.8955 |
| 1 | 0.8955 |
| 10 | 0.8956 |
| 100 | 0.8959 |
| 1000 | 0.8985 |

## Learned weights (logit of "red wins")

| Feature | Weight |
|---|---|
| bias | -0.3188 |
| red open twos | 0.1781 |
| yellow open twos | -0.1427 |
| red open threes | 0.2320 |
| yellow open threes | -0.4274 |
| red discs in the centre column | 0.1442 |
| yellow discs in the centre column | -0.0927 |
| red threats on odd rows | 0.5579 |
| red threats on even rows | 0.0826 |
| yellow threats on odd rows | -0.1860 |
| yellow threats on even rows | -0.1450 |
| red can win right now | 0.2176 |
| yellow can win right now | -0.2193 |
| red to move | 0.5227 |

## Who wins from here? 21964 positions from 1000 held-out games

| Predictor | Log loss (bits, lower is better) | Accuracy on decisive games |
|---|---|---|
| Always the average | 0.9995 | 54.0% |
| Hand-written score, calibrated | 0.9360 | 61.3% |
| **Learned model** | **0.9349** | **61.4%** |

## Learned vs hand-written evaluation, same search depth, 100 held-out openings x 2 colours

| Depth | Learned wins | Draws | Hand-written wins | Learned score |
|---|---|---|---|---|
| 1 | 68 | 22 | 110 | 39.5% |
| 2 | 109 | 14 | 77 | 58.0% |
| 3 | 120 | 17 | 63 | 64.3% |
| 4 | 101 | 7 | 92 | 52.3% |
| 5 | 122 | 28 | 50 | 68.0% |
| 6 | 117 | 13 | 70 | 61.8% |

## Positions searched (mean over 20 positions)

| Depth | Minimax | Alpha-beta, left to right | Alpha-beta, centre first |
|---|---|---|---|
| 1 | 8 | 8 | 8 |
| 2 | 57 | 38 | 31 |
| 3 | 335 | 184 | 114 |
| 4 | 2253 | 774 | 314 |
| 5 | 13364 | 3195 | 946 |
| 6 | 88775 | 11702 | 2312 |
| 7 | - | 43589 | 7407 |
| 8 | - | 145726 | 17152 |

## Difficulty levels against a random player

| Level | Depth | Random moves | Win rate |
|---|---|---|---|
| Beginner | 1 | 30% | 99.0% |
| Easy | 2 | 0% | 100.0% |
| Medium | 4 | 0% | 100.0% |
| Hard | 6 | 0% | 100.0% |
