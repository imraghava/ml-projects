"""Prompt format, target serialisation and robust JSON scoring."""

from __future__ import annotations

import json
import re

from .data import FIELDS

SYSTEM = (
    "You extract loan details from notes. Reply with only a JSON object with these keys: "
    + ", ".join(FIELDS)
    + ". loan_type is one of personal, auto, home_improvement, education, business. "
    "employment_type is one of salaried, self_employed, contract, unemployed. Amounts are whole dollars, "
    "interest_rate is a decimal fraction (14% -> 0.14), days_past_due is 0 when the loan is current."
)

ONE_SHOT = (
    "Customer has a car loan of $12,000, $8,050 left, 9.5% over 36 months, 30 days late, "
    "works as a contractor, score 610.",
    {
        "loan_type": "auto",
        "loan_amount": 12000,
        "outstanding_balance": 8050,
        "interest_rate": 0.095,
        "term_months": 36,
        "days_past_due": 30,
        "employment_type": "contract",
        "credit_score": 610,
    },
)


def to_json(target: dict) -> str:
    return json.dumps({k: target[k] for k in FIELDS}, separators=(", ", ": "))


def messages(note: str, one_shot: bool = False) -> list[dict]:
    msgs = [{"role": "system", "content": SYSTEM}]
    if one_shot:
        msgs += [{"role": "user", "content": ONE_SHOT[0]}, {"role": "assistant", "content": to_json(ONE_SHOT[1])}]
    return msgs + [{"role": "user", "content": note}]


def render_prompt(tokenizer, note: str, one_shot: bool = False) -> str:
    """Use the model's chat template when it has one, otherwise a plain instruction format."""
    msgs = messages(note, one_shot)
    if getattr(tokenizer, "chat_template", None):
        return tokenizer.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    text = "".join(f"### {m['role']}\n{m['content']}\n" for m in msgs)
    return text + "### assistant\n"


def parse(text: str) -> dict | None:
    match = re.search(r"\{.*?\}", text, flags=re.S)
    if not match:
        return None
    try:
        obj = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    return obj if isinstance(obj, dict) else None


def _norm(key: str, value):
    if value is None:
        return None
    if key in ("loan_type", "employment_type"):
        return str(value).strip().lower().replace("-", "_").replace(" ", "_")
    try:
        v = float(str(value).replace(",", "").replace("$", "").replace("%", ""))
    except ValueError:
        return None
    if key == "interest_rate":
        v = v / 100 if v > 1 else v
        return round(v, 4)
    return round(v)


def field_scores(pred: dict | None, target: dict) -> dict[str, bool]:
    return {k: pred is not None and _norm(k, pred.get(k)) == _norm(k, target[k]) for k in FIELDS}
