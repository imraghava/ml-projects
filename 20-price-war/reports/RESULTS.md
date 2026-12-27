# Results

Written by `train/train.php` (79.7 s). Simulated market (logit demand, Calvano et al. 2020), 15 prices from 1.428 to 1.970. Competitive (Nash) price 1.473, monopoly price 1.925.

Profit gain: 0% = the competitive profit, 100% = what a monopoly (or a perfect cartel) would make.

## Choosing the settings (tuning seeds 1-25)

| alpha | beta | mean profit gain | converged | mean rounds |
|---|---|---|---|---|
| 0.05 | 5e-6 | 84.9% | 100% | 1,013,315 |
| 0.05 | 1e-5 | 77.2% | 100% | 673,668 |
| 0.05 | 2e-5 | 72.3% | 100% | 465,581 |
| 0.10 | 5e-6 | 90.2% | 100% | 1,080,329 |
| 0.10 | 1e-5 | 79.7% | 100% | 726,009 |
| 0.10 | 2e-5 | 76.9% | 100% | 432,347 |
| 0.15 | 5e-6 | 83.2% | 100% | 1,240,197 |
| 0.15 | 1e-5 | 84.5% | 100% | 742,129 |
| 0.15 | 2e-5 | 80.4% | 100% | 432,546 |
| 0.20 | 5e-6 | 79.9% | 100% | 1,230,131 |
| 0.20 | 1e-5 | 78.5% | 100% | 809,603 |
| 0.20 | 2e-5 | 80.5% | 100% | 416,965 |
| 0.25 | 5e-6 | 79.2% | 100% | 1,316,937 |
| 0.25 | 1e-5 | 77.5% | 100% | 773,352 |
| 0.25 | 2e-5 | 81.9% | 100% | 428,483 |

Chosen (highest profit with at least 90% converged): alpha 0.10, beta 5e-6.

## Held-out test (seeds 1001-1100, used once)

| Pricing method | Mean profit gain (95% CI) | Mean price | Converged | Punish a cut | A cut pays off | Back to the old prices after |
|---|---|---|---|---|---|---|
| Always the competitive price | 0.0% | 1.473 | | | | |
| Two best-response bots | 10.2% (± 0.6) | 1.501 | 100% | n/a | n/a | |
| Q-learning shops without memory | 96.4% (± 0.7) | 1.864 | 100% | 0% | 100% | 1.0 rounds |
| **Q-learning shops that remember the last prices** | **86.5%** (± 2.0) | 1.810 | 100% | 81% | 13% | 4.7 rounds |
| Monopoly (for reference) | 100.0% | 1.925 | | | | |

## Against rivals they never trained with (trained shop frozen, 200 rounds, mean over the 100 test pairs)

| Rival | Trained shop's profit | Rival's profit | A competitive-price shop's profit vs the same rival | Trained shop beats it |
|---|---|---|---|---|
| Always the competitive (Nash) price | 0.2116 | 0.2428 | 0.2202 | 0% of pairs |
| Always the monopoly price | 0.3816 | 0.1745 | 0.3661 | 79% of pairs |
| Undercutter: one step below your last price (never below Nash) | 0.2306 | 0.2387 | 0.2202 | 60% of pairs |
| Copycat: charges your last price | 0.2396 | 0.2399 | 0.2202 | 73% of pairs |
| Best response: the most profit this round against your last price | 0.2254 | 0.2426 | 0.2202 | 70% of pairs |

Competitive profit per shop per round: 0.2229. Monopoly: 0.3375.
