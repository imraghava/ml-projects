"""``stacking run`` — champion vs. stacked challenger, with a promotion decision."""

from __future__ import annotations

import argparse
import json


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="stacking", description="Stacked-ensemble challenger")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="Paired CV + test + business value; writes reports/")
    p.add_argument("--rows", type=int, default=20_000)
    p.add_argument("--repeats", type=int, default=2)
    p.add_argument("--out", default="reports")
    args = parser.parse_args(argv)

    from .evaluate import run

    s = run(args.out, args.rows, repeats=args.repeats)
    for name, r in s.items():
        print(f"== {name}")
        print(json.dumps({k: r[k] for k in ("cv", "test", "policy_net_value", "meta_weights", "decision")}, indent=2))


if __name__ == "__main__":
    main()
