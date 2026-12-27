"""Builds the static site in dist/: Vite bundles the page, the Web Worker and php-wasm (PHP 8.3 compiled to
WebAssembly, from npm, so nothing is loaded from a CDN and the site works offline and in the APK); then this adds the
PHP code (lib/PriceWar/), the trained shops and the results, and fills in the service worker's file list.

    npm ci                      # php-wasm, Vite, Capacitor
    php train/train.php         # writes build/agents.json and reports/
    python3 scripts/build_site.py
    python3 -m http.server -d dist 8020
"""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
AGENTS = ROOT / "build" / "agents.json"
PHP_FILES = ["autoload", "Market", "Session", "Bots", "Json", "App"]


def main() -> None:
    for need, hint in [(ROOT / "node_modules" / "@php-wasm" / "web", "run 'npm ci' first"), (AGENTS, "run 'php train/train.php' first")]:
        if not need.exists():
            sys.exit(f"{need.relative_to(ROOT)} is missing: {hint}")
    subprocess.run(["npx", "vite", "build", "--logLevel", "warn"], cwd=ROOT, check=True)
    (DIST / "php" / "PriceWar").mkdir(parents=True)
    for f in PHP_FILES:
        shutil.copy(ROOT / "lib" / "PriceWar" / f"{f}.php", DIST / "php" / "PriceWar" / f"{f}.php")
    shutil.copy(AGENTS, DIST / "agents.json")
    shutil.copy(ROOT / "reports" / "results.json", DIST / "results.json")
    wasm = sorted(DIST.rglob("*.wasm"))
    if len(wasm) != 1:
        sys.exit(f"expected exactly one PHP .wasm in dist, found {[str(w.relative_to(DIST)) for w in wasm]}")
    files = sorted(str(p.relative_to(DIST)) for p in DIST.rglob("*") if p.is_file() and p.name != "sw.js")
    big = {str(w.relative_to(DIST)) for w in wasm}
    shell = [f for f in files if f not in big]
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.encode())
        digest.update((DIST / f).read_bytes())
    sw = (DIST / "sw.js").read_text()
    sw = sw.replace("__VERSION__", digest.hexdigest()[:12]).replace("__ASSETS__", json.dumps(["./"] + shell, indent=2))
    (DIST / "sw.js").write_text(sw)
    size = sum((DIST / f).stat().st_size for f in files)
    print(f"Built {DIST}: {len(files)} files, {size / 1e6:.1f} MB ({len(shell)} app files precached; PHP's .wasm cached on first use)")


if __name__ == "__main__":
    main()
