"""Builds the static site into dist/: the web app, the Python package, Pyodide and an offline cache list.

    npm ci                        # downloads Pyodide into node_modules/
    python scripts/build_site.py  # writes dist/
    python -m http.server -d dist 8000
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
PYODIDE_FILES = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]


def main() -> None:
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(ROOT / "web", DIST)

    py_out = DIST / "py" / "negotiate"
    py_out.mkdir(parents=True)
    files = sorted(p.name for p in (ROOT / "src" / "negotiate").glob("*.py") if p.name != "cli.py")
    for name in files:
        shutil.copy(ROOT / "src" / "negotiate" / name, py_out / name)
    (DIST / "py" / "files.json").write_text(json.dumps(files))

    pyo_src = ROOT / "node_modules" / "pyodide"
    pyo_out = DIST / "pyodide"
    pyo_out.mkdir()
    for name in PYODIDE_FILES:
        shutil.copy(pyo_src / name, pyo_out / name)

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
    print(f"Built {DIST} ({len(assets)} files, {size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
