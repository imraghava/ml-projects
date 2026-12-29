# Results: Tragedy of the Commons (written by train/Train.scala)

Five fishers share one simulated lake for 50 seasons. Each group of five Q-learning fishers trained for 4000 lakes; three groups (seeds 1-3) per rule. Settings were chosen on 100 validation lakes (seeds 10001-10100); the chosen settings were measured once on 200 held-out test lakes (seeds 20001-20200). Profit is the total of all five fishers over the 50 seasons (taxes and fines are shared back out, so they don't change it).

## Held-out test lakes

| Rule (setting chosen on validation) | Learned fishers: lakes collapsed | Learned: profit | Learned: fish left | Myopic fishers: lakes collapsed | Myopic: profit |
|---|---|---|---|---|---|
| Open access (no rules) | 37.0% | 162.9 | 10.8 | 100.0% | 65.2 |
| **Catch quota: 20% of the fish a season** | 0.0% | **549.3** | 62.7 | 0.0% | 548.6 |
| Landing tax: 0.50 per tonne | 0.0% | 425.3 | 38.7 | 100.0% | 75.5 |
| One boat each, inspected, fine 8.0 per extra boat | 0.0% | 548.7 | 62.6 | 0.0% | 548.6 |
| Closed season below 60 tonnes | 0.0% | 518.1 | 52.3 | 0.0% | 518.2 |
| Reference: everyone keeps a promise of one boat, no rules | 0.0% | 548.6 | 62.6 | | |

Best rule on the validation lakes: **Catch quota: 20% of the fish a season**.

## Validation lakes: every candidate

| Rule | Learned: collapsed | Learned: profit | Learned: fish left | Learned: boats per fisher | Boats over the limit | Myopic: collapsed | Myopic: profit |
|---|---|---|---|---|---|---|---|
| Open access (no rules) (chosen) | 37.3% | 163.9 | 10.6 | 1.72 |  | 100.0% | 66.6 |
| Catch quota: 10% of the fish a season | 0.0% | 350.3 | 85.8 | 1.00 |  | 0.0% | 350.5 |
| Catch quota: 15% of the fish a season | 0.0% | 489.5 | 75.2 | 1.00 |  | 0.0% | 489.7 |
| Catch quota: 20% of the fish a season (chosen) | 0.0% | 552.7 | 61.5 | 1.00 |  | 0.0% | 552.1 |
| Catch quota: 25% of the fish a season | 0.0% | 467.9 | 48.3 | 1.85 |  | 0.0% | 437.4 |
| Catch quota: 30% of the fish a season | 0.0% | 412.4 | 37.6 | 1.75 |  | 0.0% | 288.4 |
| Catch quota: 40% of the fish a season | 0.0% | 242.5 | 19.2 | 1.61 |  | 100.0% | 103.2 |
| Landing tax: 0.10 per tonne | 33.3% | 171.4 | 11.5 | 1.66 |  | 100.0% | 66.6 |
| Landing tax: 0.20 per tonne | 0.0% | 214.2 | 16.9 | 1.44 |  | 100.0% | 66.6 |
| Landing tax: 0.30 per tonne | 0.0% | 230.0 | 17.7 | 1.33 |  | 100.0% | 66.9 |
| Landing tax: 0.40 per tonne | 0.0% | 220.2 | 17.4 | 1.39 |  | 100.0% | 68.5 |
| Landing tax: 0.50 per tonne (chosen) | 0.0% | 427.9 | 37.8 | 1.30 |  | 100.0% | 78.1 |
| Landing tax: 0.60 per tonne | 0.0% | 384.1 | 31.7 | 1.29 |  | 13.0% | 218.1 |
| One boat each, inspected, fine 0.5 per extra boat | 0.0% | 232.0 | 17.9 | 1.32 | 42.7% | 100.0% | 69.5 |
| One boat each, inspected, fine 1.0 per extra boat | 0.0% | 240.1 | 19.6 | 1.54 | 46.3% | 0.0% | 203.3 |
| One boat each, inspected, fine 2.0 per extra boat | 0.0% | 424.2 | 36.4 | 1.33 | 22.7% | 0.0% | 321.8 |
| One boat each, inspected, fine 4.0 per extra boat | 0.0% | 538.8 | 53.7 | 1.12 | 9.7% | 0.0% | 493.9 |
| One boat each, inspected, fine 8.0 per extra boat (chosen) | 0.0% | 552.2 | 61.3 | 1.00 | 0.1% | 0.0% | 552.1 |
| Closed season below 20 tonnes | 0.0% | 241.6 | 18.6 | 1.26 |  | 0.0% | 241.6 |
| Closed season below 30 tonnes | 0.0% | 344.7 | 27.4 | 1.16 |  | 0.0% | 344.7 |
| Closed season below 40 tonnes | 0.0% | 426.1 | 36.9 | 1.06 |  | 0.0% | 426.0 |
| Closed season below 50 tonnes | 0.0% | 485.3 | 43.4 | 0.97 |  | 0.0% | 485.3 |
| Closed season below 60 tonnes (chosen) | 0.0% | 521.2 | 50.2 | 0.88 |  | 0.0% | 521.4 |

## Learning curve, open access (group 1, exploring while it learns)

| Training lakes | Collapsed | Mean profit |
|---|---|---|
| 800 | 53.0% | 172.2 |
| 1600 | 49.5% | 173.3 |
| 2400 | 40.5% | 181.6 |
| 3200 | 32.5% | 181.5 |
| 4000 | 14.0% | 204.2 |

Fingerprint (JVM and Scala.js must agree): `3896.722072|519.246620|false|61.590680`
