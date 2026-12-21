"""Command line: play in the terminal, or re-run the experiments.

    negotiate play [--scenario swe-offer] [--seed 7] [--coach]
    negotiate experiments [--games 250]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .coach import advise, estimate
from .employer import Negotiation, money
from .experiments import run, to_markdown
from .scenarios import BY_ID, get

REPORTS = Path(__file__).resolve().parents[2] / "reports"


def _play(args: argparse.Namespace) -> None:
    neg = Negotiation.start(get(args.scenario), args.seed)
    shown = 0
    while not neg.done:
        for e in neg.events[shown:]:
            print(f"{'Boss' if e.who == 'employer' else 'You '}: {e.text}")
        shown = len(neg.events)
        if args.coach and not neg.is_final:
            b = estimate(neg.scenario, neg.offers, neg.hints)
            a = advise(neg, b)
            print(f"  coach: their limit is probably {money(b.quantile(.1))}–{money(b.quantile(.9))}; "
                  f"try asking {money(a.ask)} ({a.p_within:.0%} chance they can pay it)")
        prompt = "accept or decline? " if neg.is_final else "your ask (or 'accept'): "
        reply = input(prompt).strip().lower().replace("$", "").replace(",", "")
        if reply in ("accept", "a", "yes", "y"):
            neg.accept()
        elif reply in ("decline", "d", "no", "n") and neg.is_final:
            neg.decline()
        elif reply.isdigit() and not neg.is_final:
            neg.ask(int(reply))
    for e in neg.events[shown:]:
        print(f"{'Boss' if e.who == 'employer' else 'You '}: {e.text}")
    s = neg.summary()
    print(f"\nResult: {s['outcome']} at {money(s['salary'])}. The boss's hidden limit was {money(s['limit'])}.")


def _experiments(args: argparse.Namespace) -> None:
    res = run(args.games)
    REPORTS.mkdir(exist_ok=True)
    (REPORTS / "results.json").write_text(json.dumps(res, indent=2) + "\n")
    (REPORTS / "RESULTS.md").write_text(to_markdown(res))
    print(to_markdown(res))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="negotiate", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    pl = sub.add_parser("play", help="negotiate in the terminal")
    pl.add_argument("--scenario", default="swe-offer", choices=sorted(BY_ID))
    pl.add_argument("--seed", type=int, default=7)
    pl.add_argument("--coach", action="store_true", help="show the Bayesian coach's advice")
    pl.set_defaults(fn=_play)
    ex = sub.add_parser("experiments", help="re-create reports/RESULTS.md")
    ex.add_argument("--games", type=int, default=250, help="bosses per scenario")
    ex.set_defaults(fn=_experiments)
    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
