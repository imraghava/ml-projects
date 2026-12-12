"""Command-line entry points: ``loan-recovery train`` and ``loan-recovery predict``."""

from __future__ import annotations

import argparse
import json
import logging

import joblib
import pandas as pd

from .policy import choose_actions
from .train import run


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="loan-recovery", description="Smart loan recovery system")
    sub = parser.add_subparsers(dest="command", required=True)

    t = sub.add_parser("train", help="Train models, evaluate policies and write reports")
    t.add_argument("--config", default="configs/default.yaml")

    p = sub.add_parser("predict", help="Score a CSV of loans and recommend an action for each")
    p.add_argument("input_csv")
    p.add_argument("--model", default="models/loan_recovery.joblib")
    p.add_argument("--output", default="predictions.csv")

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    if args.command == "train":
        print(json.dumps(run(args.config), indent=2))
    else:
        bundle = joblib.load(args.model)
        df = pd.read_csv(args.input_csv)
        proba = bundle["model"].predict_proba(df[bundle["features"]])[:, 1]
        df["p_default"] = proba.round(4)
        df["recommended_action"] = choose_actions(proba, df["outstanding_balance"].to_numpy(), bundle["actions"])
        df.to_csv(args.output, index=False)
        logging.info("Wrote %d recommendations to %s", len(df), args.output)


if __name__ == "__main__":
    main()
