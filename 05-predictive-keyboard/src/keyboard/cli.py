"""``keyboard build-corpus | run | export-web | suggest``"""

from __future__ import annotations

import argparse
import json


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="keyboard", description="Predictive keyboard (Kneser-Ney n-grams)")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("build-corpus", help="Tokenise Markdown docs: keyboard build-corpus name=path [name=path ...]")
    p.add_argument("sources", nargs="+")
    p.add_argument("--out", default="data/sentences.jsonl")
    sub.add_parser("run", help="Evaluate models, write reports/")
    p = sub.add_parser("export-web", help="Write web/model.json")
    p.add_argument("--out", default="web/model.json")
    p = sub.add_parser("suggest", help='keyboard suggest "you can"')
    p.add_argument("text")
    args = parser.parse_args(argv)

    if args.command == "build-corpus":
        from .corpus import build

        print(json.dumps(build(dict(s.split("=", 1) for s in args.sources), args.out), indent=2))
        return
    from .evaluate import run

    result = run()
    if args.command == "run":
        s = result["summary"]
        print(json.dumps({k: s[k] for k in ("corpus", "perplexity", "keyboard", "examples")}, indent=2))
    elif args.command == "export-web":
        from .export_web import export

        print(f"wrote {args.out} ({export(result['tables'], args.out) / 1e6:.2f} MB)")
    else:
        from .corpus import TOKEN
        from .suggest import suggest

        words = TOKEN.findall(args.text.lower())
        prefix = "" if args.text.endswith(" ") or not words else words.pop()
        print(suggest(result["tables"], result["model"].vocab, words, prefix))


if __name__ == "__main__":
    main()
