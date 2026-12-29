"""Builds the static site in dist/: the page, the Scala code compiled to JavaScript by Scala.js (build/commons.js), the
results, the PWA files, and fills in the service worker's file list. Nothing loads from a CDN, so the site works offline
and inside the APK.

    scala-cli --power package --js --js-module-kind es --js-mode release core js -o build/commons.js -f
    python3 scripts/build_site.py
    python3 -m http.server -d dist 8024
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
JS = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "commons.js"


def main() -> None:
    if not JS.exists():
        sys.exit(f"{JS} is missing: link the Scala.js code first (see the docstring)")
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "web" / "public", DIST)
    for f in ["index.html", "app.js", "style.css"]:
        shutil.copy(ROOT / "web" / f, DIST / f)
    shutil.copy(JS, DIST / "commons.js")
    shutil.copy(ROOT / "reports" / "results.json", DIST / "results.json")
    files = sorted(str(p.relative_to(DIST)) for p in DIST.rglob("*") if p.is_file() and p.name != "sw.js")
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.encode())
        digest.update((DIST / f).read_bytes())
    sw = (DIST / "sw.js").read_text()
    sw = sw.replace("__VERSION__", digest.hexdigest()[:12]).replace("__ASSETS__", json.dumps(["./"] + files, indent=2))
    (DIST / "sw.js").write_text(sw)
    size = sum((DIST / f).stat().st_size for f in files)
    print(f"Built {DIST}: {len(files)} files, {size / 1e3:.0f} kB (Scala.js: {JS.stat().st_size / 1e3:.0f} kB), all precached")


if __name__ == "__main__":
    main()
