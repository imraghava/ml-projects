"""Checks that a fresh training run gives the committed results (timing aside).

    scripts/scala.sh run Train /tmp/retrain
    python3 scripts/check_results.py /tmp/retrain/results.json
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
t = {x["rule"]["label"]: (x["learned"]["collapse_pct"], x["learned"]["mean_profit"]) for x in new["test"]}
print(f"results match: best rule {new['best']['label']}; test lakes (collapse %, profit): {t}")
