"""Checks that a fresh training run gives the committed results (timing aside).

    lua train/train.lua /tmp/retrain/reports /tmp/retrain/model.json
    python3 scripts/check_results.py /tmp/retrain/reports/results.json
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TIMING = {"seconds"}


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
d = {x["depth"]: x["learned_score"] for x in new["duels"]}
p = new["prediction"]
print(f"results match: learned evaluation scores {d} by depth against the hand-written one; "
      f"log loss {p['learned']['log_loss']} vs {p['hand']['log_loss']} bits")
