"""``loanserve build | verify | serve``"""

from __future__ import annotations

import argparse
import json
import logging
import os


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="loanserve", description="Loan risk model packaging and serving")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("build", help="Train the champion and write a versioned, checksummed bundle")
    p.add_argument("--out", default="models/current")
    p.add_argument("--version", default="1.0.0")
    p = sub.add_parser("verify", help="Check a bundle's checksum and print its metadata")
    p.add_argument("--dir", default="models/current")
    p = sub.add_parser("serve", help="Run the API with uvicorn")
    p.add_argument("--dir", default="models/current")
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--port", type=int, default=8000)
    p.add_argument("--workers", type=int, default=1)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    if args.command == "build":
        from .bundle import build

        meta = build(args.out, model_version=args.version)
        print(json.dumps({k: meta[k] for k in ("model_version", "metrics_holdout", "sha256")}, indent=2))
    elif args.command == "verify":
        from .bundle import load

        b = load(args.dir)
        print(f"OK  {b.metadata['model_name']} v{b.version}  sha256 {b.metadata['sha256'][:16]}…")
    else:
        import uvicorn

        os.environ["MODEL_DIR"] = args.dir
        uvicorn.run("loanserve.api:app", host=args.host, port=args.port, workers=args.workers)


if __name__ == "__main__":
    main()
