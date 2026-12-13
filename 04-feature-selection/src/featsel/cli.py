"""``featsel run`` — evaluate every selection method and write reports/."""

from __future__ import annotations

import argparse
import json


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="featsel", description="Feature selection benchmark")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="Run all selectors and write metrics + charts")
    p.add_argument("--rows", type=int, default=12_000)
    p.add_argument("--out", default="reports")
    args = parser.parse_args(argv)

    from .evaluate import run

    summary = run(args.out, args.rows)
    table = {
        k: {
            "kept": v["kept"],
            "junk_kept": v["junk_kept"],
            "redundant_kept": v["redundant_kept"],
            "auc": v["logreg"]["roc_auc"],
            "xgb_auc": v["xgboost"]["roc_auc"],
        }
        for k, v in summary["methods"].items()
    }
    print(json.dumps(table, indent=2))


if __name__ == "__main__":
    main()
