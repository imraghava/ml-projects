"""Checks that a fresh training run gives the committed results (timing aside).

    php train/train.php /tmp/retrain/reports /tmp/retrain/agents.json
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
q, z, b = new["test"]["qlearn"], new["test"]["memoryless"], new["test"]["best_response"]
print(f"results match: Q-learning profit gain {q['gain']}% (best-response bots {b['gain']}%, memoryless {z['gain']}%); "
      f"punish a cut {q['punished']}% vs {z['punished']}%; a cut pays {q['cut_pays']}% vs {z['cut_pays']}%")
