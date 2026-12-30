"""Builds the static site in dist/: the page, the C++ compiled to WebAssembly by Emscripten (build/route.js and
build/route.wasm), the Chicago street graph, the results, the PWA files, and fills in the service worker's file
list. Nothing loads from a CDN, so the site works offline and inside the APK.

    em++ ... -o build/route.js   (see scripts/build_wasm.sh)
    python3 scripts/build_site.py
    python3 -m http.server -d dist 8026
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
BUILD = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build"


def main() -> None:
    for f in ["route.js", "route.wasm"]:
        if not (BUILD / f).exists():
            sys.exit(f"{BUILD / f} is missing: compile the C++ with Emscripten first (scripts/build_wasm.sh)")
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "web" / "public", DIST)
    for f in ["index.html", "app.js", "style.css"]:
        shutil.copy(ROOT / "web" / f, DIST / f)
    for f in ["route.js", "route.wasm"]:
        shutil.copy(BUILD / f, DIST / f)
    shutil.copy(ROOT / "data" / "graph.bin", DIST / "graph.bin")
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
    wasm = (BUILD / "route.wasm").stat().st_size + (BUILD / "route.js").stat().st_size
    print(f"Built {DIST}: {len(files)} files, {size / 1e3:.0f} kB (WebAssembly + glue: {wasm / 1e3:.0f} kB), all precached")


if __name__ == "__main__":
    main()
