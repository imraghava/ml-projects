# Choosing how to generate the training games (written by train/tune_data.sh)

Learned evaluation vs the hand-written one on 50 tuning openings x 2 colours (not the test openings).

| Search depth of the data players | Random moves | Random opening moves | Score at depth 1 | 2 | 3 | 4 | Mean |
|---|---|---|---|---|---|---|---|
| 3 | 15% | none | 40.0% | 57.0% | 66.0% | 55.0% | 54.5% |
| 3 | 5% | 0 to 8 | 51.5% | 43.0% | 70.5% | 50.0% | 53.8% |
| 4 | 5% | 0 to 8 | 15.0% | 18.0% | 39.0% | 25.0% | 24.2% |
| 2 | 10% | 0 to 8 | 33.0% | 52.5% | 54.5% | 53.0% | 48.2% |
