# Corpus source

`corpus.jsonl` is built from the English FastAPI documentation
(https://github.com/fastapi/fastapi, `docs/en/docs` and `docs_src`), commit
`a11076c7e22a1d756f3641e7e4a8d8b4b886b229` (2026-12-11), MIT licence; see
`LICENSE-fastapi-docs.txt`.

It stands in for an organisation's internal engineering documentation. To rebuild
it or index your own Markdown docs:

    rag-agent ingest /path/to/docs --out data/corpus.jsonl
