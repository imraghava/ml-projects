"""Builds the static site in dist/: the page (web/), the R code (R/), the results, and webR (R compiled to
WebAssembly, from the npm package, so nothing is loaded from a CDN and the site works offline and in the APK).

    npm ci                       # gets webR
    python3 scripts/build_site.py
    python3 -m http.server -d dist 8018
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
WEBR = ROOT / "node_modules" / "webr" / "dist"
R_FILES = ["json.R", "santa.R", "features.R", "trained.R", "api.R"]


NODE_HEADER = """import { createRequire } from 'module';
import { fileURLToPath as urlESMPluginFileURLToPath } from "url";
import { dirname as pathESMPluginDirname} from "path";
const require = createRequire(import.meta.url);
var __filename = urlESMPluginFileURLToPath(import.meta.url);
var __dirname = pathESMPluginDirname(urlESMPluginFileURLToPath(import.meta.url));
"""
BROWSER_HEADER = """// build_site.py: the npm build of webR starts with Node-only imports; in the browser they are never used.
const require = () => { throw new Error("require is not available in the browser"); };
var __filename = "", __dirname = "";
"""


def patch_webr(path: Path) -> None:
    """The npm package's webr.mjs targets Node and bundlers; swap its Node-only header for a browser one."""
    lines = path.read_text().split("\n")
    want = NODE_HEADER.strip().split("\n")
    if [ln.strip() for ln in lines[:len(want)]] != [ln.strip() for ln in want]:
        sys.exit("webr.mjs header changed: update NODE_HEADER in build_site.py")
    path.write_text(BROWSER_HEADER + "\n".join(lines[len(want):]))


def main() -> None:
    if not (WEBR / "R.wasm").exists():
        sys.exit("webR is missing: run 'npm ci' first")
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(ROOT / "web", DIST)
    (DIST / "R").mkdir()
    for f in R_FILES:
        shutil.copy(ROOT / "R" / f, DIST / "R" / f)
    shutil.copy(ROOT / "reports" / "results.json", DIST / "results.json")
    shutil.copytree(WEBR, DIST / "webr", ignore=shutil.ignore_patterns("*.map", "*.d.ts", "tests", "repl", "webr.cjs", "webr.js"))
    patch_webr(DIST / "webr" / "webr.mjs")
    files = sorted(str(p.relative_to(DIST)) for p in DIST.rglob("*") if p.is_file() and p.name != "sw.js")
    shell = [f for f in files if not f.startswith("webr/")]
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.encode())
        digest.update((DIST / f).read_bytes())
    sw = (DIST / "sw.js").read_text()
    sw = sw.replace("__VERSION__", digest.hexdigest()[:12]).replace("__ASSETS__", json.dumps(["./"] + shell, indent=2))
    (DIST / "sw.js").write_text(sw)
    size = sum((DIST / f).stat().st_size for f in files)
    print(f"Built {DIST}: {len(files)} files, {size / 1e6:.1f} MB ({len(shell)} app files precached, webR cached on first use)")


if __name__ == "__main__":
    main()
