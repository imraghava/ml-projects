"""Builds the static site in dist/: the page (web/), the Ruby code (lib/story/), the trained models, the results, and
ruby.wasm (Ruby compiled to WebAssembly, from its npm package, so nothing is loaded from a CDN and the site works
offline and in the APK).

    npm ci                                   # gets ruby.wasm
    scripts/get_data.sh && ruby train/train.rb   # writes build/models.bin and reports/
    python3 scripts/build_site.py
    python3 -m http.server -d dist 8019
"""

import base64
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
RUBY_WASM = ROOT / "node_modules" / "@ruby" / "3.4-wasm-wasi" / "dist" / "ruby.wasm"
RUBY_JS = ROOT / "node_modules" / "@ruby" / "wasm-wasi" / "dist" / "browser.umd.js"
MODELS = ROOT / "build" / "models.bin"
RUBY_FILES = ["text", "vocab", "kneser_ney", "corpus", "spinner", "json", "app"]
BIG = {"vendor/ruby.wasm", "models.b64"}  # cached the first time they are fetched, not on install


def main() -> None:
    for need, hint in [(RUBY_WASM, "run 'npm ci' first"), (MODELS, "run 'ruby train/train.rb' first")]:
        if not need.exists():
            sys.exit(f"{need.relative_to(ROOT)} is missing: {hint}")
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(ROOT / "web", DIST)
    (DIST / "ruby" / "story").mkdir(parents=True)
    for f in RUBY_FILES:
        shutil.copy(ROOT / "lib" / "story" / f"{f}.rb", DIST / "ruby" / "story" / f"{f}.rb")
    (DIST / "vendor").mkdir()
    shutil.copy(RUBY_WASM, DIST / "vendor" / "ruby.wasm")
    shutil.copy(RUBY_JS, DIST / "vendor" / "browser.umd.js")
    (DIST / "models.b64").write_bytes(base64.b64encode(MODELS.read_bytes()))
    shutil.copy(ROOT / "reports" / "results.json", DIST / "results.json")
    files = sorted(str(p.relative_to(DIST)) for p in DIST.rglob("*") if p.is_file() and p.name != "sw.js")
    shell = [f for f in files if f not in BIG]
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.encode())
        digest.update((DIST / f).read_bytes())
    sw = (DIST / "sw.js").read_text()
    sw = sw.replace("__VERSION__", digest.hexdigest()[:12]).replace("__ASSETS__", json.dumps(["./"] + shell, indent=2))
    (DIST / "sw.js").write_text(sw)
    size = sum((DIST / f).stat().st_size for f in files)
    print(f"Built {DIST}: {len(files)} files, {size / 1e6:.1f} MB ({len(shell)} app files precached; ruby.wasm and the models cached on first use)")


if __name__ == "__main__":
    main()
