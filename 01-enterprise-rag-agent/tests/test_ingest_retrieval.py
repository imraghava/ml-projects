from pathlib import Path

import numpy as np

from ragagent.ingest import chunk_page, clean_markdown, page_url
from ragagent.retrieval import BM25, tokenize


def test_page_urls():
    assert page_url("index") == "https://fastapi.tiangolo.com/"
    assert page_url("tutorial/index") == "https://fastapi.tiangolo.com/tutorial/"
    assert page_url("tutorial/cors") == "https://fastapi.tiangolo.com/tutorial/cors/"


def test_clean_markdown_handles_admonitions_links_and_html(tmp_path: Path):
    raw = "/// tip | Pro tip\n\nUse [the docs](https://x.y) and <dfn title='t'>parsing</dfn>.\n\n///\n![img](a.png)"
    out = clean_markdown(raw, tmp_path, tmp_path)
    assert "Tip: Pro tip" in out
    assert "Use the docs and parsing." in out
    assert "///" not in out and "img" not in out


def test_clean_markdown_inlines_code_includes(tmp_path: Path):
    (tmp_path / "ex.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n")
    out = clean_markdown("Example:\n\n{* ./ex.py hl[2] *}\n", tmp_path, tmp_path)
    assert "```python\nfrom fastapi import FastAPI" in out


def test_chunk_page_keeps_heading_path_and_anchor():
    text = (
        "# Query Parameters { #query-parameters }\n\n" + "intro words " * 10 + "\n\n"
        "## Defaults { #defaults }\n\n" + "default values explained here " * 5
    )
    chunks = chunk_page("tutorial/query-params", text)
    assert [c.section for c in chunks] == ["", "Defaults"]
    assert chunks[1].url.endswith("/tutorial/query-params/#defaults")
    assert chunks[1].header == "Query Parameters › Defaults"


def test_chunk_page_never_splits_code_blocks():
    code = "```python\n" + "\n".join(f"x{i} = {i}" for i in range(40)) + "\n```"
    text = "# T\n\n" + ("word " * 200 + "\n\n") + code + "\n\n" + ("more " * 200)
    for c in chunk_page("p", text, max_words=120):
        assert c.text.count("```") % 2 == 0


def test_tokenize_splits_identifiers_and_drops_stopwords():
    toks = tokenize("How do I set the status_code?")
    assert "status_code" in toks and "status" in toks and "code" in toks
    assert "how" not in toks and "the" not in toks


def test_bm25_prefers_exact_rare_terms():
    bm = BM25(["the cat sat", "dependency injection with Depends", "cats and dogs"])
    scores = bm.scores("Depends")
    assert int(np.argmax(scores)) == 1


def test_hybrid_search_finds_paraphrase(toy_retriever):
    res = toy_retriever.search("how can my react frontend on a different origin call the api", k=3)
    assert res.hits[0].chunk.page == "cors"


def test_all_modes_return_k_hits(toy_retriever):
    for mode in ("dense", "hybrid"):
        assert len(toy_retriever.search("upload a file", k=2, mode=mode).hits) == 2
    # keyword mode only returns chunks that share a term with the query
    assert 1 <= len(toy_retriever.search("upload a file", k=2, mode="bm25").hits) <= 2


def test_coverage_separates_in_scope_from_off_topic(toy_retriever):
    inside = toy_retriever.search("How do I upload files?", 3).coverage
    outside = toy_retriever.search("What is the capital of France?", 3).coverage
    assert inside > 0.6 and outside < 0.2


def test_python_comments_in_code_are_not_headings():
    text = "# Lifespan\n\nIntro text for the page goes here, long enough.\n\n```python\n# ...\nx = 1\n```\n"
    assert {c.title for c in chunk_page("advanced/lifespan", text)} == {"Lifespan"}
