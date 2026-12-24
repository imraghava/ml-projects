# Results (written by `core/bin/train.dart`; do not edit by hand)

150 gifts: 120 used in training, 30 held out completely.
Simulated people: 4000 train, 600 dev (to choose settings), 2000 test (scored once).
120000 training examples (6.7% loved), 345 features.
Chosen on dev: L2 = 0.00001, popularity blend = 0.5.

## All 150 gifts (relevant = each test person's true top 10)

| Method | Top pick is a favourite | Hit@5 | Precision@5 | NDCG@10 | Over budget in top 5 | Unsuitable in top 5 |
|---|---|---|---|---|---|---|
| Random gifts | 6.5% | 29.2% | 6.7% | 0.055 | 33.6% | 49.4% |
| Most loved gifts overall (popularity) | 34.9% | 75.5% | 25.2% | 0.220 | 9.7% | 41.8% |
| Hand-written tag rules | 75.4% | 97.7% | 62.6% | 0.554 | 0.7% | 0.0% |
| **Learned content-based model** | 82.1% | 99.3% | 69.2% | 0.630 | 2.2% | 0.0% |
| Learned model + popularity (hybrid) | 86.8% | 99.6% | 71.7% | 0.656 | 2.3% | 0.0% |

## Only the 30 gifts never seen in training (relevant = true top 5 of those 30)

| Method | Top pick is a favourite | Hit@5 | Precision@5 | NDCG@10 | Over budget in top 5 | Unsuitable in top 5 |
|---|---|---|---|---|---|---|
| Random gifts | 15.5% | 63.3% | 16.7% | 0.222 | 36.0% | 43.7% |
| Hand-written tag rules | 82.2% | 99.6% | 61.1% | 0.760 | 6.8% | 6.1% |
| **Learned content-based model** | 80.3% | 99.7% | 65.2% | 0.785 | 4.1% | 8.6% |
| Learned model + popularity (hybrid) | 80.3% | 99.7% | 65.2% | 0.785 | 4.1% | 8.6% |

Popularity is left out here: it has no data on gifts nobody has seen, so they would all tie. The hybrid equals the model here for the same reason.

## What the model learned

Strongest links between an interest you pick and a gift tagged with a *different* interest: Fashion → Art & crafts (1.0668), Wellness → Fitness (1.0622), Gardening → Cooking (0.822), Gardening → Art & crafts (0.7637), Music → Tech (0.7535), Games → Tech (0.7507), Outdoors → Fitness (0.7463), Art & crafts → Gardening (0.7055).
Average weight for the same interest: 2.3407. Weight for "doesn't suit them": -6.8553; per unit over budget: -10.6041.
