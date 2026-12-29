# Results (written by src/FragmentDetective.Trainer)

2100 test blocks of 512 bytes from 700 files the model never saw, 14 file types. Chance: 7.1%.

## Choosing the model (validation blocks only)

| Setting | Validation accuracy |
|---|---|
| Maximum entropy (SDCA), L2 1e-4 | 75.7% |
| Maximum entropy (SDCA), L2 1e-2 | 61.4% |
| Boosted trees (FastTree, one-vs-all), 100 trees x 20 leaves | 83.0% |
| Boosted trees (FastTree, one-vs-all), 200 trees x 31 leaves | 83.1% |

Chosen: **Boosted trees (FastTree, one-vs-all), 200 trees x 31 leaves**, then retrained on train + validation.

## Held-out test

| Method | Accuracy | Macro F1 | Answers "unknown" |
|---|---|---|---|
| Magic-number check (header-based tools) | 0.0% | 0.0% | 99.4% |
| Entropy nearest-centroid rule | 50.7% | 49.3% | 0.0% |
| ML.NET: Boosted trees (FastTree, one-vs-all), 200 trees x 31 leaves | 82.1% | 82.3% | 0.0% |

Right type in the model's top two guesses: 91.1%. Speed: 0.110 ms per block on one core.

## Per type (ML.NET model)

| Type | Precision | Recall | F1 | Entropy rule recall | Most often mistaken for |
|---|---|---|---|---|---|
| JPEG photo | 97.8% | 88.7% | 93.0% | 15.3% | gz |
| PNG image | 50.8% | 60.7% | 55.3% | 54.7% | zip |
| GIF image | 81.6% | 86.0% | 83.8% | 64.7% | gz |
| BMP bitmap | 95.9% | 94.0% | 94.9% | 37.3% | gif |
| PDF document | 100.0% | 98.0% | 99.0% | 96.7% | gz |
| ZIP archive | 35.3% | 31.3% | 33.2% | 6.0% | gz |
| Gzip file | 32.7% | 34.7% | 33.7% | 18.7% | png |
| WAV audio | 99.3% | 94.7% | 96.9% | 52.0% | bmp |
| Linux program (ELF) | 98.0% | 96.7% | 97.3% | 44.7% | bmp |
| Plain text | 82.7% | 82.7% | 82.7% | 47.3% | html |
| Web page (HTML) | 83.2% | 82.7% | 82.9% | 41.3% | txt |
| JSON data | 100.0% | 100.0% | 100.0% | 74.0% |  |
| CSV table | 99.3% | 100.0% | 99.7% | 66.0% |  |
| XML data | 100.0% | 100.0% | 100.0% | 90.7% |  |
