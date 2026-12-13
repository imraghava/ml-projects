"""``loraft data | run | push``"""

from __future__ import annotations

import argparse
import json
import os

BASE = "HuggingFaceTB/SmolLM2-135M-Instruct"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="loraft", description="LoRA fine-tuning for loan-note extraction")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("data", help="Generate train/val/test JSONL")
    p.add_argument("--out", default="data")
    p = sub.add_parser("run", help="Baseline → LoRA training → evaluation → reports/")
    p.add_argument("--base", default=BASE)
    p.add_argument("--epochs", type=float, default=2.0)
    p.add_argument("--max-steps", type=int, default=None)
    p.add_argument("--n-eval", type=int, default=300)
    p = sub.add_parser("push", help="Upload the adapter + model card to the Hugging Face Hub")
    p.add_argument("--repo", required=True)
    args = parser.parse_args(argv)

    if args.command == "data":
        from .data import build

        print(json.dumps(build(args.out), indent=2))
    elif args.command == "run":
        from .model import TrainConfig
        from .pipeline import run_all

        m = run_all(args.base, ".", TrainConfig(epochs=args.epochs, max_steps=args.max_steps), args.n_eval)
        print(open("reports/RESULTS.md").read())
        print(json.dumps(m["parameters"]))
    else:
        from .pipeline import push_to_hub

        print(push_to_hub("adapter", "reports", args.repo, os.environ["HF_TOKEN"]))


if __name__ == "__main__":
    main()
