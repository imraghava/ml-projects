"""Builds the static site into dist/: the web app, DuckDB-WASM, Pyodide, the Python package, the data and an
offline cache list.

    npm ci                        # downloads Pyodide, DuckDB-WASM and esbuild into node_modules/
    python scripts/build_site.py  # writes dist/
    python -m http.server -d dist 8027
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
NM = ROOT / "node_modules"
PYODIDE_FILES = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"]
DUCKDB_FILES = ["duckdb-eh.wasm", "duckdb-browser-eh.worker.js"]
DATA_FILES = ["repo.json", "planned.csv", "families.csv"]

sys.path.insert(0, str(ROOT / "src"))
from review.tables import csv_texts, setup_sql  # noqa: E402


def main() -> None:
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.copytree(ROOT / "web", DIST, ignore=shutil.ignore_patterns("duckdb-entry.js"))

    duck = DIST / "duckdb"
    duck.mkdir()
    subprocess.run([str(NM / ".bin" / "esbuild"), str(ROOT / "web" / "duckdb-entry.js"), "--bundle", "--format=esm",
                    "--minify", "--log-level=warning", f"--outfile={duck / 'duckdb.mjs'}"], check=True)
    for name in DUCKDB_FILES:
        shutil.copy(NM / "@duckdb" / "duckdb-wasm" / "dist" / name, duck / name)

    pyo = DIST / "pyodide"
    pyo.mkdir()
    for name in PYODIDE_FILES:
        shutil.copy(NM / "pyodide" / name, pyo / name)

    code = sorted(p.name for p in (ROOT / "src" / "review").glob("*.py") if p.name not in {"cli.py", "tables.py"})
    (DIST / "py" / "review").mkdir(parents=True)
    (DIST / "py" / "data").mkdir()
    for name in code:
        shutil.copy(ROOT / "src" / "review" / name, DIST / "py" / "review" / name)
    for name in DATA_FILES:
        shutil.copy(ROOT / "data" / name, DIST / "py" / "data" / name)
    (DIST / "py" / "files.json").write_text(json.dumps({"code": code, "data": DATA_FILES}))

    (DIST / "tables").mkdir()
    for name, text in csv_texts(str(ROOT / "data")).items():
        (DIST / "tables" / f"{name}.csv").write_text(text)
    (DIST / "tables" / "setup.sql").write_text(setup_sql())
    (DIST / "sql").mkdir()
    shutil.copy(ROOT / "sql" / "dashboard.sql", DIST / "sql" / "dashboard.sql")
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
