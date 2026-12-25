"""Checks that a fresh training run gives the same model as the committed R/trained.R (coefficients to 1e-6)."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def parse(path):
    s = Path(path).read_text()
    feats = re.search(r"features = c\(([^)]*)\)", s).group(1)
    coef = [float(x) for x in re.search(r"coef = c\(([^)]*)\)", s).group(1).split(",")]
    return feats, coef


f1, c1 = parse(ROOT / "R" / "trained.R")
f2, c2 = parse(sys.argv[1])
assert f1 == f2, f"features differ: {f1} vs {f2}"
for a, b in zip(c1, c2):
    assert abs(a - b) <= 1e-6 * max(1.0, abs(a)), f"coefficient {a} vs {b}"
print("trained.R reproduced by a fresh training run")
