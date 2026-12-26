"""Checks that a fresh training run gives the committed results (timings aside).

    ruby train/train.rb data/gutenberg /tmp/retrain/reports /tmp/retrain/models.bin
    python3 scripts/check_results.py /tmp/retrain/reports/results.json
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMING = {"seconds_per_story"}


def strip(v):
    if isinstance(v, dict):
        return {k: strip(x) for k, x in v.items() if k not in TIMING}
    if isinstance(v, list):
        return [strip(x) for x in v]
    return v


new = strip(json.loads(Path(sys.argv[1]).read_text()))
old = strip(json.loads((ROOT / "reports" / "results.json").read_text()))
if new != old:
    for k in old:
        if new.get(k) != old[k]:
            print(f"::error::results differ in '{k}'")
    sys.exit(1)
t, w, c = new["test"]["mean"], new["who_wrote"]["100"], new["copying"]
print(f"results match: mean test perplexity {t['model']} (unigram {t['unigram']}, bigram {t['bigram_add_one']}); "
      f"who wrote 100 tokens {w['model']}% (word counts {w['unigram']}%); copied 8-word runs {c['mean_generated']}%")
