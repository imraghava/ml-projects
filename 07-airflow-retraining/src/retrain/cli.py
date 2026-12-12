"""``retrain simulate`` — replay 12 months through the pipeline steps."""

from __future__ import annotations

import argparse


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="retrain", description="Loan model retraining pipeline")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("simulate", help="Run 12 monthly cycles (economic shock from month 6)")
    p.add_argument("--months", type=int, default=12)
    p.add_argument("--home", default="/tmp/retrain_sim")
    p.add_argument("--out", default="reports")
    args = parser.parse_args(argv)

    from .simulate import run

    s = run(args.home, args.out, args.months)
    print(f"{'month':>5} {'shock':>5} {'maxPSI':>6} {'actual':>7} {'pred(pipe)':>10} {'pred(static)':>12}  decision")
    for r in s["months"]:
        print(
            f"{r['month']:>5} {r['shock']:>5.2f} {r['max_psi']:>6.3f} {r['live']['actual_rate']:>7.1%} "
            f"{r['live']['predicted_rate']:>10.1%} {r['static']['predicted_rate']:>12.1%}  "
            f"{r['decision']:<8} {r['reason']}"
        )
    print(
        f"retrains: {s['retrains']}  promotions: {s['promotions']}  "
        f"extra net recovery vs never retraining: ${s['extra_value_vs_static']:,.0f}"
    )


if __name__ == "__main__":
    main()
