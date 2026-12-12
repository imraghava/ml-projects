"""``rag-agent ingest | eval | ask | serve``"""

from __future__ import annotations

import argparse
import json


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="rag-agent", description="Enterprise RAG agent")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ingest", help="Chunk a folder of Markdown docs into data/corpus.jsonl")
    p.add_argument("docs_dir")
    p.add_argument("--out", default="data/corpus.jsonl")

    p = sub.add_parser("eval", help="Measure retrieval, guardrail and answer grounding")
    p.add_argument("--questions", default="eval/questions.jsonl")
    p.add_argument("--embedder", default="lsa", choices=["lsa", "minilm", "auto"])
    p.add_argument("--out", default="reports")

    p = sub.add_parser("ask", help="Ask one question from the terminal")
    p.add_argument("question")
    p.add_argument("--embedder", default="auto", choices=["lsa", "minilm", "auto"])

    p = sub.add_parser("serve", help="Run the REST API")
    p.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)

    if args.command == "ingest":
        from .ingest import build_corpus

        chunks = build_corpus(args.docs_dir, args.out)
        print(f"Wrote {len(chunks)} chunks from {len({c.page for c in chunks})} pages to {args.out}")
    elif args.command == "eval":
        from . import evaluate
        from .agent import RagAgent
        from .ingest import load_corpus
        from .retrieval import HybridRetriever, make_embedder
        from .service import DEFAULT_CORPUS

        retriever = HybridRetriever(load_corpus(DEFAULT_CORPUS), make_embedder(args.embedder))
        print(json.dumps(evaluate.run(retriever, args.questions, args.out, RagAgent(retriever)), indent=2))
    elif args.command == "ask":
        from .service import get_agent

        ans = get_agent(embedder=args.embedder).answer(args.question)
        print(ans.text, "\n")
        for s in ans.cited_sources:
            print(f"[{s.number}] {s.chunk.header}\n    {s.chunk.url}")
        print(f"\n{ans.engine} · {ans.latency_ms:.0f} ms")
    else:
        import uvicorn

        uvicorn.run("ragagent.api:app", host="0.0.0.0", port=args.port)


if __name__ == "__main__":
    main()
