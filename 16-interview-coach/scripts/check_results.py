"""Re-checks the committed results: compares reports/results.json with a fresh training run.

    dotnet run --project src/Coach.Trainer -c Release -- /tmp/retrain
    python3 scripts/check_results.py /tmp/retrain/reports/results.json
Numbers must agree to 1e-3 (they normally agree exactly; the tolerance allows for floating-point differences between machines).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def walk(a, b, path=""):
    if isinstance(a, dict):
        assert set(a) == set(b), f"{path}: keys differ"
        for k in a:
            walk(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list):
        assert len(a) == len(b), f"{path}: lengths differ"
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]")
    elif isinstance(a, (int, float)) and not isinstance(a, bool):
        assert abs(a - b) <= 1e-3, f"{path}: committed {a}, re-trained {b}"
    else:
        assert a == b, f"{path}: committed {a!r}, re-trained {b!r}"


committed = json.loads((ROOT / "reports" / "results.json").read_text())
fresh = json.loads(Path(sys.argv[1]).read_text())
walk(committed, fresh)
print("results.json reproduced by a fresh training run")
