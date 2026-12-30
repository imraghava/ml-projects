"""Checks that a fresh training run gives the committed results: every count and cost must match, and the model
weights to 12 significant digits.
Times in milliseconds (and the total run time) are left out, because they depend on the machine.

    build/train data/graph.bin /tmp/retrain && python3 scripts/check_results.py /tmp/retrain/results.json
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def strip(x):
    if isinstance(x, dict):
        return {k: strip(v) for k, v in x.items() if not k.startswith("mean_ms") and k not in ("run_seconds_native", "precompute_ms_native")}
    if isinstance(x, list):
        return [strip(v) for v in x]
    if isinstance(x, float):
        return float(f"{x:.12g}")  # the model weights are written with 17 digits; compilers may differ in the last one
    return x


def main(fresh_path):
    committed = strip(json.load(open(ROOT / "reports" / "results.json")))
    fresh = strip(json.load(open(fresh_path)))
    if committed != fresh:
        for k in committed:
            if committed[k] != fresh.get(k):
                print(f"differs: {k}\n  committed: {json.dumps(committed[k])[:600]}\n  fresh:     {json.dumps(fresh.get(k))[:600]}")
        sys.exit("the fresh run does not match reports/results.json")
    t = fresh["test"]
    print("results match:", ", ".join(f"{k} {v['mean_expanded']:.0f} nodes ({v['optimal_pct']}% fastest)" for k, v in t.items()))


if __name__ == "__main__":
    main(sys.argv[1])
