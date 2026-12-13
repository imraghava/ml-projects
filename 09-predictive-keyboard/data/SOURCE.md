# Corpus source

`sentences.jsonl` is built with `keyboard build-corpus` from the English documentation of three
MIT-licensed projects (licences alongside):

| Source | Repository | Commit |
|---|---|---|
| FastAPI | https://github.com/fastapi/fastapi (`docs/en/docs`) | a11076c |
| Pydantic | https://github.com/pydantic/pydantic (`docs`) | fbe42e1 |
| Typer | https://github.com/fastapi/typer (`docs`) | 2af372f |

Code blocks, tables and markup are removed (this is a prose keyboard). Documents, not
sentences, are split 85/15 into train/test, so no test page is ever seen in training.
