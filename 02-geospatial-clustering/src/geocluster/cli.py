"""``geocluster run | export-web``"""

from __future__ import annotations

import argparse
import json


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="geocluster", description="Geospatial clustering of US airports")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("run", help="Compare methods, write metrics + charts to reports/")
    p.add_argument("--k", type=int, default=12)
    p.add_argument("--out", default="reports")
    p = sub.add_parser("export-web", help="Write web/data.json for the interactive map")
    p.add_argument("--out", default="web/data.json")
    args = parser.parse_args(argv)

    from .evaluate import run

    if args.command == "run":
        s = run(args.out, args.k)["summary"]
        print(
            json.dumps(
                {k: s[k] for k in ("data", "hub_placement", "by_region", "nearest_neighbour_wrong_pct", "dbscan")},
                indent=2,
            )
        )
    else:
        from .export_web import export

        export(run("reports"), args.out)
        print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
