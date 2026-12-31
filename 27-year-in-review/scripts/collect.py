"""Collects the facts the dashboard shows, straight from the repository's git history, frozen at one commit.

    python scripts/collect.py            # writes data/repo.json from commit CUTOFF

Everything is read with `git show` / `git ls-tree` / `git log` at CUTOFF (the last commit before this project
started), so the output is the same on any machine with the full history, and CI checks it.
"""

from __future__ import annotations

import csv
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUTOFF = "d15d03257d84adba8ee53ba7ce761d6969866ef9"  # "Project 26: demo video ..." (Dec 30, 2026)

CODE = {
    ".py": "Python", ".cs": "C#", ".razor": "C#", ".ts": "TypeScript", ".js": "JavaScript", ".mjs": "JavaScript",
    ".java": "Java", ".kt": "Kotlin", ".dart": "Dart", ".R": "R", ".r": "R", ".rb": "Ruby", ".php": "PHP",
    ".lua": "Lua", ".scala": "Scala", ".cpp": "C++", ".hpp": "C++", ".h": "C++", ".html": "HTML", ".css": "CSS",
    ".sql": "SQL", ".sh": "Shell", ".yml": "YAML", ".yaml": "YAML",
}
SKIP = re.compile(r"(package-lock\.json|\.min\.js$|/data/|/vendor/|/wwwroot/lib/|/node_modules/)")


def git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True,
                          env={**os.environ, "TZ": "America/Chicago"}).stdout


def clean_readme(md: str) -> str:
    """README text for the language model: no code blocks, links, images, HTML, numbers or markdown signs."""
    md = re.sub(r"```.*?```", " ", md, flags=re.S)
    md = re.sub(r"`[^`]*`", " ", md)
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", md)
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)
    md = re.sub(r"https?://\S+", " ", md)
    md = re.sub(r"<[^>]+>", " ", md)
    md = re.sub(r"[0-9][0-9.,%×x:]*", " ", md)
    md = re.sub(r"[#*_|>\-=~]+", " ", md)
    return re.sub(r"\s+", " ", md).strip()


def is_test(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    pattern = r"(^test_|_test\.|Test\.|Tests\.|\.test\.|_spec\.)"
    return "/tests/" in path or "/test/" in path or bool(re.search(pattern, name))


def main() -> None:
    built = list(csv.DictReader(open(ROOT / "data" / "built.csv")))
    folders = {b["folder"] for b in built}
    root_readme = git("show", f"{CUTOFF}:README.md")
    headline = {}
    for line in root_readme.splitlines():
        m = re.match(r"\| (\d\d) \| \[([^\]]+)\]\(([^)]+)\)[^|]*\| (.*) \| ✅", line)
        if m:
            headline[m.group(3)] = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", m.group(4)).replace("**", "")

    files = git("ls-tree", "-r", "-l", "--full-tree", CUTOFF).splitlines()
    loc: dict[str, dict[str, int]] = {f: {} for f in folders}
    tests: dict[str, int] = {f: 0 for f in folders}
    nfiles: dict[str, int] = {f: 0 for f in folders}
    workflows = {}
    for row in files:
        meta, path = row.split("\t", 1)
        size = int(meta.split()[3]) if meta.split()[3] != "-" else 0
        top = path.split("/", 1)[0]
        if path.startswith(".github/workflows/"):
            workflows[path] = git("show", f"{CUTOFF}:{path}")
            continue
        if top not in folders:
            continue
        nfiles[top] += 1
        ext = "." + path.rsplit(".", 1)[-1] if "." in path.rsplit("/", 1)[-1] else ""
        lang = CODE.get(ext)
        if not lang or SKIP.search(path) or size > 300_000:
            continue
        n = git("show", f"{CUTOFF}:{path}").count("\n")
        loc[top][lang] = loc[top].get(lang, 0) + n
        if is_test(path):
            tests[top] += 1
    for body in workflows.values():
        for f in folders:
            if f'"{f}/**"' in body:
                loc[f]["YAML"] = loc[f].get("YAML", 0) + body.count("\n")

    commits = []
    log = git("log", CUTOFF, "--format=@%h %ad", "--date=format-local:%Y-%m-%d", "--name-only")
    for block in log.split("@")[1:]:
        lines = [x for x in block.strip().splitlines() if x.strip()]
        sha, day = lines[0].split()
        touched = sorted({p.split("/", 1)[0] for p in lines[1:]} & (folders | {"leetcode"}))
        for t in touched or ["(repo)"]:
            commits.append({"sha": sha, "day": day, "folder": t})

    projects = []
    for b in built:
        f = b["folder"]
        md = git("show", f"{CUTOFF}:{f}/README.md")
        live = re.search(r"huggingface\.co/spaces/imraghava/([a-z0-9-]+)", md)
        projects.append({
            "num": int(b["num"]), "folder": f, "title": b["title"], "language": b["language"], "runs_in": b["runs_in"],
            "family": b["family"], "headline": headline.get(f, ""),
            "live": f"https://huggingface.co/spaces/imraghava/{live.group(1)}" if live else None,
            "files": nfiles[f], "test_files": tests[f], "loc": dict(sorted(loc[f].items())),
            "commits": sum(1 for c in commits if c["folder"] == f),
            "first_day": min((c["day"] for c in commits if c["folder"] == f), default=None),
            "text": clean_readme(md),
        })
    day = git("show", "-s", "--format=%ad", "--date=format-local:%Y-%m-%d", CUTOFF).strip()
    out = {"cutoff": CUTOFF, "cutoff_day": day,
           "total_commits": len({c["sha"] for c in commits}), "projects": projects, "commits": commits}
    (ROOT / "data" / "repo.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(f"{len(projects)} projects, {out['total_commits']} commits up to {out['cutoff_day']}", file=sys.stderr)


if __name__ == "__main__":
    main()
