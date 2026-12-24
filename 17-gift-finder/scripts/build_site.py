"""Turns Flutter's web build into the site in dist/: drops Flutter's own service worker, and writes ours (sw.js)
with the list of files to keep for offline use and a version that changes whenever any file changes.

    cd app && flutter build web --release && cd ..
    python3 scripts/build_site.py              # app/build/web -> dist/
    python3 -m http.server -d dist 8017
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def main(web: Path) -> None:
    if not (web / "main.dart.js").exists():
        sys.exit(f"{web} has no main.dart.js: run 'flutter build web' in app/ first")
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(web, DIST)
    for junk in ["flutter_service_worker.js", ".last_build_id"]:
        (DIST / junk).unlink(missing_ok=True)
    for p in DIST.rglob("*.symbols"):
        p.unlink()
    shutil.copy(ROOT / "reports" / "results.json", DIST / "results.json")
    files = sorted(str(p.relative_to(DIST)) for p in DIST.rglob("*") if p.is_file() and p.name != "sw.js")
    # Keep the CanvasKit build Chrome uses and the plain one; skip the experimental skwasm and wimp builds.
    offline = [f for f in files if "skwasm" not in f and "wimp" not in f and not f.startswith("results.json")]
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.encode())
        digest.update((DIST / f).read_bytes())
    sw = (DIST / "sw.js").read_text()
    sw = sw.replace("__VERSION__", digest.hexdigest()[:12]).replace("__ASSETS__", json.dumps(["./"] + offline, indent=2))
    (DIST / "sw.js").write_text(sw)
    size = sum((DIST / f).stat().st_size for f in files)
    off = sum((DIST / f).stat().st_size for f in offline)
    print(f"Built {DIST}: {len(files)} files, {size / 1e6:.1f} MB ({len(offline)} files, {off / 1e6:.1f} MB kept offline)")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "app" / "build" / "web")
