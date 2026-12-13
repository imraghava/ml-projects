"""Turn Markdown documentation into tokenised sentences, split by document (no leakage)."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

TOKEN = re.compile(r"[a-z0-9]+(?:[_'][a-z0-9]+)*")
SKIP_FILES = {"release-notes.md", "external-links.md", "fastapi-people.md", "contributing.md", "changelog.md"}


def clean(md: str) -> str:
    text = re.sub(r"```.*?```", " ", md, flags=re.S)  # code blocks: this is a prose keyboard
    text = re.sub(r"\{[*#][^}]*\}", " ", text)  # mkdocs includes / anchors
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)  # images
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # links -> text
    text = re.sub(r"<[^>]+>", " ", text)  # html
    text = re.sub(r"^\s*(#+|/{3,4}.*|[-*]\s|\d+\.\s|>\s*|\|.*)", " ", text, flags=re.M)  # headings, lists, tables
    return text.replace("`", "").replace("*", "")


def sentences(text: str) -> list[list[str]]:
    out = []
    for chunk in re.split(r"(?<=[.!?])\s+|\n\s*\n", text):
        toks = TOKEN.findall(chunk.lower())
        if len(toks) >= 3:
            out.append(toks)
    return out


def build(doc_roots: dict[str, str | Path], out_path: str | Path, test_share: float = 0.15) -> dict:
    """doc_roots: source name -> docs folder. Writes JSONL rows {source, doc, split, tokens}."""
    rows = []
    for source, root in doc_roots.items():
        for md in sorted(Path(root).rglob("*.md")):
            if md.name in SKIP_FILES or "/reference/" in str(md) or "/img/" in str(md):
                continue
            doc = f"{source}/{md.relative_to(root)}"
            bucket = int(hashlib.md5(doc.encode()).hexdigest(), 16) % 1000 / 1000
            split = "test" if bucket < test_share else "train"
            for toks in sentences(clean(md.read_text(encoding="utf-8", errors="ignore"))):
                rows.append({"source": source, "doc": doc, "split": split, "tokens": toks})
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return {
        "sentences": len(rows),
        "tokens": sum(len(r["tokens"]) for r in rows),
        "test_docs": len({r["doc"] for r in rows if r["split"] == "test"}),
        "train_docs": len({r["doc"] for r in rows if r["split"] == "train"}),
    }


def load(path: str | Path, split: str) -> list[list[str]]:
    with Path(path).open() as fh:
        return [r["tokens"] for r in map(json.loads, fh) if r["split"] == split]
