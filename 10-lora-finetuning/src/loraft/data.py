"""Synthetic but realistic loan notes → structured JSON (an Intelligent Document Processing task).

Each record comes from project 03's loan generator, so the ground truth is exact. It is then
written up in one of eight styles: call-centre notes, emails, terse system logs, abbreviations,
reordered fields and varied number formats ("$25,000", "25k", "USD 25000"; "14%", "0.14"). Two
styles are never used for training: the "unseen" test set measures generalisation to new formats.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from loan_recovery.data import generate_portfolio

FIELDS = [
    "loan_type",
    "loan_amount",
    "outstanding_balance",
    "interest_rate",
    "term_months",
    "days_past_due",
    "employment_type",
    "credit_score",
]
TRAIN_STYLES = ["call_note", "email", "system_log", "abbrev", "narrative", "bullet"]
UNSEEN_STYLES = ["ticket", "voicemail"]

LOAN_WORDS = {
    "personal": ["personal loan", "personal", "PL"],
    "auto": ["auto loan", "car loan", "vehicle finance"],
    "home_improvement": ["home improvement loan", "home-improvement", "HI loan"],
    "education": ["student loan", "education loan", "edu loan"],
    "business": ["business loan", "SME loan", "small business loan"],
}
EMP_WORDS = {
    "salaried": ["salaried", "full-time employee", "on payroll"],
    "self_employed": ["self-employed", "runs own business", "freelancer"],
    "contract": ["contractor", "on a contract", "contract worker"],
    "unemployed": ["unemployed", "currently out of work", "between jobs"],
}


def money(x: float, r: random.Random) -> str:
    x = round(x)
    styles = [f"${x:,}", f"{x:,} USD", f"USD {x}", f"{x} dollars"]
    if x >= 1000 and x % 100 == 0:  # "25.3k" only when it is exact, so every note fully determines its JSON
        styles.append(f"${x / 1000:g}k")
    return r.choice(styles)


def rate(x: float, r: random.Random) -> str:
    pct = round(x * 100, 2)
    return r.choice([f"{pct:g}%", f"{pct:g} percent", f"{pct:g}% APR", f"rate {x:.4f}".rstrip("0")])


def dpd(d: int, r: random.Random) -> str:
    if d == 0:
        return r.choice(["current on payments", "0 days past due", "not delinquent", "no arrears"])
    return r.choice([f"{d} days past due", f"{d} DPD", f"{d} days late", f"past due {d}d", f"{d} days in arrears"])


def render(row: dict, style: str, r: random.Random) -> str:
    lt, emp = r.choice(LOAN_WORDS[row["loan_type"]]), r.choice(EMP_WORDS[row["employment_type"]])
    amt, bal, ir = money(row["loan_amount"], r), money(row["outstanding_balance"], r), rate(row["interest_rate"], r)
    term, late, score = int(row["term_months"]), dpd(int(row["days_past_due"]), r), int(row["credit_score"])
    if style == "call_note":
        return (
            f"Spoke with customer re their {lt}. Original amount {amt}, {bal} still outstanding at {ir} over "
            f"{term} months. Account is {late}. Customer is {emp}; bureau score {score}."
        )
    if style == "email":
        return (
            f"Hi team,\nQuick summary on the {lt}: borrowed {amt} on a {term}-month term at {ir}. Balance now "
            f"{bal}. Status: {late}. Borrower is {emp} and has a credit score of {score}.\nThanks"
        )
    if style == "system_log":
        return (
            f"type={lt} | principal={amt} | bal={bal} | apr={ir} | term={term}m | dpd_status={late} | "
            f"emp={emp} | fico={score}"
        )
    if style == "abbrev":
        return f"{lt}; amt {amt}; o/s {bal}; {ir}; {term} mo; {late}; {emp}; FICO {score}"
    if style == "narrative":
        return (
            f"The borrower, who is {emp} with a credit score of {score}, took out a {lt} for {amt} over "
            f"{term} months at {ir}. They owe {bal} and are {late}."
        )
    if style == "bullet":
        parts = [
            f"- Product: {lt}",
            f"- Amount: {amt}",
            f"- Outstanding: {bal}",
            f"- Rate: {ir}",
            f"- Term: {term} months",
            f"- Delinquency: {late}",
            f"- Employment: {emp}",
            f"- Score: {score}",
        ]
        r.shuffle(parts)
        return "\n".join(parts)
    if style == "ticket":  # unseen in training
        return (
            f"[CASE] Collections review. Score {score}. {late.capitalize()}. Remaining balance {bal} of an "
            f"original {amt}. Term {term} months @ {ir}. Product: {lt}. Employment: {emp}."
        )
    if style == "voicemail":  # unseen in training
        return (
            f"Hey, it's about the {lt} account, they're {emp}. Um, it was {amt} originally, {term} month term, "
            f"{ir}. Looks like {bal} left and they're {late}. Score shows {score}. Call me back."
        )
    raise ValueError(style)


def target(row: dict) -> dict:
    return {
        "loan_type": row["loan_type"],
        "loan_amount": round(float(row["loan_amount"])),
        "outstanding_balance": round(float(row["outstanding_balance"])),
        "interest_rate": round(float(row["interest_rate"]), 4),
        "term_months": int(row["term_months"]),
        "days_past_due": int(row["days_past_due"]),
        "employment_type": row["employment_type"],
        "credit_score": int(row["credit_score"]),
    }


def make_split(n: int, styles: list[str], seed: int) -> list[dict]:
    r = random.Random(seed)
    df = generate_portfolio(n, seed=seed)
    return [{"text": render(row, r.choice(styles), r), "target": target(row)} for row in df.to_dict("records")]


def build(out_dir: str | Path, n_train: int = 2000, n_val: int = 200, n_test: int = 300) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    splits = {
        "train": make_split(n_train, TRAIN_STYLES, 1),
        "val": make_split(n_val, TRAIN_STYLES, 2),
        "test_seen": make_split(n_test, TRAIN_STYLES, 3),
        "test_unseen": make_split(n_test, UNSEEN_STYLES, 4),
    }
    for name, rows in splits.items():
        (out / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return {k: len(v) for k, v in splits.items()}


def load(path: str | Path) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
