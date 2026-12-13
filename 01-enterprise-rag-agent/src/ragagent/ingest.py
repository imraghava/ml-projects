"""Turn a folder of Markdown documentation into clean, citable chunks.

Each chunk keeps the page title, the heading path it sits under and a deep link
(page URL + heading anchor), so every answer can cite exactly where it came from.
The corpus used here is the FastAPI documentation (MIT licence), standing in for
an organisation's internal engineering docs.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

BASE_URL = "https://fastapi.tiangolo.com"

# Pages that are changelogs, people lists or banners rather than knowledge.
SKIP = {
    "release-notes.md",
    "external-links.md",
    "fastapi-people.md",
    "contributing.md",
    "management.md",
    "management-tasks.md",
    "_llm-test.md",
    "agent-banner.md",
    "translation-banner.md",
    "newsletter.md",
    "help-fastapi.md",
}
SKIP_DIRS = {"reference", "css", "js", "img", "overrides"}

HEADING = re.compile(r"^(#{1,4})\s+(.*?)\s*(\{\s*#([\w-]+)\s*\})?\s*$")
INCLUDE = re.compile(r"\{\*\s*([^\s*]+)[^*]*\*\}")
MAX_CODE_LINES = 30


@dataclass
class Chunk:
    id: str
    page: str  # e.g. "tutorial/query-params"
    title: str
    section: str  # heading path below the title, "" for the intro
    url: str
    text: str

    @property
    def header(self) -> str:
        return f"{self.title} › {self.section}" if self.section else self.title

    def for_index(self) -> str:
        """Text that gets embedded and keyword-indexed: headings add strong context."""
        return f"{self.header}\n{self.text}"


def page_url(page: str) -> str:
    if page == "index":
        return f"{BASE_URL}/"
    if page.endswith("/index"):
        return f"{BASE_URL}/{page[: -len('index')]}"
    return f"{BASE_URL}/{page}/"


def _resolve_include(match: re.Match, md_dir: Path, docs_root: Path) -> str:
    rel = match.group(1)
    for base in (md_dir, docs_root, docs_root.parent):
        path = (base / rel).resolve()
        if path.is_file():
            lines = path.read_text(encoding="utf-8", errors="ignore").strip().splitlines()
            if len(lines) > MAX_CODE_LINES:
                lines = lines[:MAX_CODE_LINES] + ["# ..."]
            return "```python\n" + "\n".join(lines) + "\n```"
    return ""


def clean_markdown(raw: str, md_dir: Path, docs_root: Path) -> str:
    text = INCLUDE.sub(lambda m: _resolve_include(m, md_dir, docs_root), raw)
    out = []
    for line in text.splitlines():
        stripped = line.strip()
        if re.fullmatch(r"/{3,4}", stripped) or stripped.startswith("//// tab"):
            continue
        adm = re.match(r"^/{3,4}\s*(\w+)\s*(?:\|\s*(.*))?$", stripped)
        if adm:
            kind, title = adm.group(1).capitalize(), (adm.group(2) or "").strip()
            out.append(f"{kind}: {title}" if title else f"{kind}:")
            continue
        out.append(line)
    text = "\n".join(out)
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # images
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # links -> link text
    text = re.sub(r"<[^>]+>", "", text)  # inline HTML (dfn, abbr, img...)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _blocks(body: str) -> list[str]:
    """Split into paragraphs while keeping fenced code blocks whole."""
    blocks, buf, in_code = [], [], False
    for line in body.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            buf.append(line)
            if not in_code:
                blocks.append("\n".join(buf))
                buf = []
            continue
        if in_code:
            buf.append(line)
        elif not line.strip():
            if buf:
                blocks.append("\n".join(buf))
                buf = []
        else:
            buf.append(line)
    if buf:
        blocks.append("\n".join(buf))
    return [b.strip() for b in blocks if b.strip()]


def _windows(blocks: list[str], max_words: int, overlap_blocks: int = 1) -> Iterator[str]:
    start = 0
    while start < len(blocks):
        words, end = 0, start
        while end < len(blocks) and (words == 0 or words + len(blocks[end].split()) <= max_words):
            words += len(blocks[end].split())
            end += 1
        yield "\n\n".join(blocks[start:end])
        if end >= len(blocks):
            break
        start = max(end - overlap_blocks, start + 1)


def chunk_page(page: str, text: str, max_words: int = 260) -> list[Chunk]:
    title, sections = page, []
    path: list[str] = []
    current_anchor, current_lines = "", []

    def flush():
        if current_lines:
            sections.append((" › ".join(path[1:]), current_anchor, "\n".join(current_lines)))

    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
        m = None if in_code else HEADING.match(line)
        if m:
            flush()
            level, heading, anchor = len(m.group(1)), m.group(2).strip(), m.group(4) or ""
            if level == 1:
                title, path = heading, [heading]
            else:
                path = path[: level - 1] + [heading]
            current_anchor, current_lines = anchor, []
        else:
            current_lines.append(line)
    flush()

    chunks, url = [], page_url(page)
    for section, anchor, body in sections:
        for i, window in enumerate(_windows(_blocks(body), max_words)):
            if len(window.split()) < 12:
                continue
            cid = f"{page}#{anchor or 'intro'}-{i}"
            chunks.append(Chunk(cid, page, title, section, url + (f"#{anchor}" if anchor else ""), window))
    return chunks


def iter_pages(docs_root: Path) -> Iterator[tuple[str, Path]]:
    for md in sorted(docs_root.rglob("*.md")):
        rel = md.relative_to(docs_root)
        if rel.name in SKIP or (rel.parts and rel.parts[0] in SKIP_DIRS):
            continue
        yield str(rel.with_suffix("")).replace("\\", "/"), md


def build_corpus(docs_root: str | Path, out_path: str | Path, max_words: int = 260) -> list[Chunk]:
    docs_root = Path(docs_root)
    chunks: list[Chunk] = []
    for page, md in iter_pages(docs_root):
        text = clean_markdown(md.read_text(encoding="utf-8"), md.parent, docs_root)
        chunks.extend(chunk_page(page, text, max_words))
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as fh:
        for c in chunks:
            fh.write(json.dumps(asdict(c), ensure_ascii=False) + "\n")
    return chunks


def load_corpus(path: str | Path) -> list[Chunk]:
    with Path(path).open(encoding="utf-8") as fh:
        return [Chunk(**json.loads(line)) for line in fh if line.strip()]
