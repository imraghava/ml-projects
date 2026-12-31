"""Writes the four tables the SQL dashboard queries (DuckDB in the browser, DuckDB in the tests) as CSV files."""

from __future__ import annotations

import csv
import io

from .model import load

COLUMNS = {
    "projects": ["num", "folder", "title", "language", "runs_in", "family", "live", "files", "test_files", "commits",
                 "first_day", "headline"],
    "loc": ["num", "language", "lines"],
    "commits": ["sha", "day", "folder"],
    "planned": ["day", "date", "language", "title", "ai_part", "family"],
}


def rows(data: dict) -> dict[str, list[list]]:
    projects = data["repo"]["projects"]
    return {
        "projects": [[p[c] if p[c] is not None else "" for c in COLUMNS["projects"]] for p in projects],
        "loc": [[p["num"], lang, n] for p in projects for lang, n in p["loc"].items()],
        "commits": [[c["sha"], c["day"], c["folder"]] for c in data["repo"]["commits"]],
        "planned": [[p[c] for c in COLUMNS["planned"]] for p in data["planned"]],
    }


def csv_texts(data_dir: str) -> dict[str, str]:
    out = {}
    for name, body in rows(load(data_dir)).items():
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(COLUMNS[name])
        w.writerows(body)
        out[name] = buf.getvalue()
    return out


def setup_sql(prefix: str = "") -> str:
    """CREATE TABLE statements over the CSV files (prefix: where the files are)."""
    return "\n".join(f"CREATE OR REPLACE TABLE {t} AS SELECT * FROM read_csv('{prefix}{t}.csv', header=true);"
                     for t in COLUMNS)
