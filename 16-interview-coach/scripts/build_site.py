"""Turns the Blazor publish output into the static site in dist/ (what Hugging Face and the Android app serve).

    dotnet publish src/Coach.Web -c Release -o build/publish
    python3 scripts/build_site.py build/publish/wwwroot
It copies the files, adds reports/results.json, and stamps the service worker with a hash of every file,
so a new build replaces the old offline copy on phones.
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def main(src: Path) -> None:
    if not (src / "_framework").exists():
        sys.exit(f"{src} has no _framework/: run dotnet publish first")
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(src, DIST, ignore=shutil.ignore_patterns("*.br", "*.gz", "web.config"))
    shutil.copy(ROOT / "reports" / "results.json", DIST / "results.json")
    assets = sorted(p.relative_to(DIST).as_posix() for p in DIST.rglob("*") if p.is_file() and p.name != "sw.js")
    digest = hashlib.sha256()
    for a in assets:
        digest.update(a.encode())
        digest.update((DIST / a).read_bytes())
    sw = (DIST / "sw.js").read_text()
    sw = sw.replace("__VERSION__", digest.hexdigest()[:12]).replace("__ASSETS__", json.dumps(["./"] + assets, indent=2))
    (DIST / "sw.js").write_text(sw)
    size = sum((DIST / a).stat().st_size for a in assets)
    print(f"Built {DIST} ({len(assets)} files, {size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "build" / "publish" / "wwwroot")
