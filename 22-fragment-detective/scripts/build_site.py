"""Builds the static site in dist/ (Hugging Face static Space and the Android app): the page, the browser model,
the exported ML.NET model, the demo evidence and the results. Run after the trainer.

    python3 scripts/build_site.py && python3 -m http.server -d dist 8022
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
if DIST.exists():
    shutil.rmtree(DIST)
shutil.copytree(ROOT / "src" / "FragmentDetective.Web" / "wwwroot", DIST)
for src, name in [("models/model.json", "model.json"), ("models/evidence.json", "evidence.json"), ("reports/results.json", "results.json")]:
    shutil.copy(ROOT / src, DIST / name)
size = sum(p.stat().st_size for p in DIST.rglob("*") if p.is_file())
print(f"Built {DIST}: {sum(1 for p in DIST.rglob('*') if p.is_file())} files, {size / 1e6:.1f} MB")
