"""Builds the static site in dist/: the page, Fengari (Lua 5.3 written in JavaScript, from npm, so nothing loads from
a CDN and the site works offline and in the APK), one Lua bundle of lib/connect4/, the trained model and the results,
and fills in the service worker's file list.

    npm ci                       # Fengari and Capacitor
    lua train/train.lua          # writes build/model.json and reports/
    python3 scripts/build_site.py
    python3 -m http.server -d dist 8021
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
MODEL = ROOT / "build" / "model.json"
FENGARI = ROOT / "node_modules" / "fengari-web" / "dist" / "fengari-web.js"
MODULES = ["json", "board", "rng", "features", "search", "players", "app"]


def lua_bundle() -> str:
    """All modules in one file: each becomes a package.preload loader, and the bundle returns the App table."""
    parts = ["-- Built by scripts/build_site.py from lib/connect4/*.lua"]
    for m in MODULES:
        src = (ROOT / "lib" / "connect4" / f"{m}.lua").read_text()
        parts.append(f'package.preload["connect4.{m}"] = function(...)\n{src}\nend')
    parts.append('return require("connect4.app")')
    return "\n".join(parts) + "\n"


def main() -> None:
    for need, hint in [(FENGARI, "run 'npm ci' first"), (MODEL, "run 'lua train/train.lua' first")]:
        if not need.exists():
            sys.exit(f"{need.relative_to(ROOT)} is missing: {hint}")
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / "web" / "public", DIST)
    for f in ["index.html", "app.js", "worker.js", "style.css"]:
        shutil.copy(ROOT / "web" / f, DIST / f)
    shutil.copy(FENGARI, DIST / "fengari-web.js")
    (DIST / "connect4.lua").write_text(lua_bundle())
    shutil.copy(MODEL, DIST / "model.json")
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
    print(f"Built {DIST}: {len(files)} files, {size / 1e3:.0f} kB, all precached for offline use")


if __name__ == "__main__":
    main()
