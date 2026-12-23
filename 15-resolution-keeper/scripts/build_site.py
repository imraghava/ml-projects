"""Builds the static site into dist/: the web page, the Kotlin engine compiled to JavaScript, and the results.

    scripts/build.sh               # compiles Kotlin to build/js/resolution.js (and runs the tests), then calls this
    python3 -m http.server -d dist 8015
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def main(engine: Path) -> None:
    if not engine.exists():
        sys.exit(f"{engine} is missing: run scripts/build.sh first")
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(ROOT / "web", DIST)
    (DIST / "js").mkdir()
    shutil.copy(engine, DIST / "js" / "resolution.js")
    shutil.copy(ROOT / "reports" / "results.json", DIST / "results.json")
    assets = sorted(str(p.relative_to(DIST)) for p in DIST.rglob("*") if p.is_file() and p.name != "sw.js")
    digest = hashlib.sha256()
    for a in assets:
        digest.update(a.encode())
        digest.update((DIST / a).read_bytes())
    sw = (DIST / "sw.js").read_text()
    sw = sw.replace("__VERSION__", digest.hexdigest()[:12]).replace("__ASSETS__", json.dumps(["./"] + assets, indent=2))
    (DIST / "sw.js").write_text(sw)
    size = sum((DIST / a).stat().st_size for a in assets)
    print(f"Built {DIST} ({len(assets)} files, {size / 1e3:.0f} KB)")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "js" / "resolution.js")
