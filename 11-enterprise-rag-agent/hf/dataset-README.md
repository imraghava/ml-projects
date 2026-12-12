---
license: mit
language:
  - en
pretty_name: FastAPI Docs RAG Evaluation Set
task_categories:
  - question-answering
  - text-retrieval
size_categories:
  - 1K<n<10K
tags:
  - rag
  - retrieval
  - evaluation
configs:
  - config_name: corpus
    data_files: corpus.jsonl
  - config_name: questions
    data_files: questions.jsonl
---

# FastAPI Docs RAG Evaluation Set

A small, hand-labelled benchmark for retrieval-augmented generation over technical documentation.

- **corpus** (1,125 rows): the English FastAPI documentation (123 pages) split on headings into
  chunks. Each chunk has `id`, `page`, `title`, `section`, a deep-link `url` and `text`, with
  referenced code examples inlined.
- **questions** (75 rows): 55 real developer questions, each labelled with the page(s) that answer
  it (`gold_pages`), plus 20 out-of-scope questions to test refusal: 10 `off_topic` and 10
  `near_miss`, i.e. technical questions about other frameworks such as Django, Spring and EF Core.

## Baselines

From the companion project (page-level, top 5 retrieved chunks):

| Retriever | Hit@1 | Hit@3 | Hit@5 | MRR@10 |
|---|---:|---:|---:|---:|
| BM25 | 0.64 | 0.87 | 0.94 | 0.76 |
| Dense (LSA-256) | 0.66 | 0.94 | 0.94 | 0.80 |
| Hybrid (RRF) | 0.62 | 0.93 | 0.96 | 0.77 |

A query-coverage guardrail with a 5-fold-CV threshold lets 94.5% of answerable questions through
and refuses 90% of off-topic and 100% of near-miss questions.

Code: https://github.com/imraghava/ml-projects/tree/main/11-enterprise-rag-agent

## Source and licence

Built from https://github.com/fastapi/fastapi (`docs/en/docs`, `docs_src`), commit `a11076c7`,
MIT licence © Sebastián Ramírez. The questions and labels are original work, also released under MIT.
