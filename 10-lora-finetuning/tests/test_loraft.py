import json
import re

from loraft.data import FIELDS, TRAIN_STYLES, UNSEEN_STYLES, build, load, make_split
from loraft.model import TrainConfig, add_lora, encode, evaluate, train
from loraft.pipeline import model_card, run_all
from loraft.prompts import field_scores, parse, to_json


def test_every_note_states_its_numbers():
    """The note must contain enough information to reproduce the target exactly."""
    for row in make_split(300, TRAIN_STYLES + UNSEEN_STYLES, seed=5):
        t, text = row["target"], row["text"]
        assert str(t["credit_score"]) in text and str(t["term_months"]) in text
        assert not re.search(r"\d+\.0 days", text)
        if t["days_past_due"]:
            assert str(t["days_past_due"]) in text


def test_unseen_styles_never_appear_in_training(tmp_path):
    build(tmp_path, 200, 20, 30)
    train_text = " ".join(r["text"] for r in load(tmp_path / "train.jsonl"))
    assert "[CASE]" not in train_text and "Call me back" not in train_text
    assert all("[CASE]" in r["text"] or "Call me back" in r["text"] for r in load(tmp_path / "test_unseen.jsonl"))


def test_parse_and_normalised_scoring():
    target = {
        "loan_type": "auto",
        "loan_amount": 12000,
        "outstanding_balance": 8050,
        "interest_rate": 0.095,
        "term_months": 36,
        "days_past_due": 30,
        "employment_type": "contract",
        "credit_score": 610,
    }
    out = (
        'Sure! {"loan_type": "Auto", "loan_amount": "$12,000", "outstanding_balance": 8050, "interest_rate": 9.5,'
        ' "term_months": 36, "days_past_due": 30, "employment_type": "contract", "credit_score": 611}'
    )
    scores = field_scores(parse(out), target)
    assert all(scores[k] for k in FIELDS if k != "credit_score") and not scores["credit_score"]
    assert parse("no json here") is None and not any(field_scores(None, target).values())


def test_loss_is_only_on_the_answer(tiny, rows):
    tok, _ = tiny
    enc = encode(tok, rows[0], max_len=1024)
    answer = tok.decode([t for t, lab in zip(enc["input_ids"], enc["labels"], strict=True) if lab != -100])
    assert json.loads(answer.replace("</s>", "")) == json.loads(to_json(rows[0]["target"]))


def test_lora_trains_only_adapter_weights_and_reduces_loss(tiny, rows):
    tok, base = tiny
    model = add_lora(base, TrainConfig(lora_r=4, lora_alpha=8))
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    assert 0 < trainable < 0.25 * total
    hist = train(
        model,
        tok,
        rows[:200],
        rows[200:],
        TrainConfig(max_steps=40, batch_size=8, eval_every=20, lr=3e-3, warmup_steps=5),
        log=lambda *_: None,
    )
    assert hist.val_loss[-1] < hist.val_loss[0] or hist.train_loss[-1] < hist.train_loss[0]
    res = evaluate(model, tok, rows[200:208], batch_size=4)
    assert set(res) >= {"valid_json_pct", "field_accuracy_pct", "exact_match_pct", "per_field_pct"}


def test_full_pipeline_writes_reports_and_card(tiny, tmp_path):
    tok, model = tiny
    m = run_all(
        "tiny-test-model",
        tmp_path,
        TrainConfig(max_steps=6, batch_size=8, eval_every=3),
        n_eval=8,
        model=model,
        tok=tok,
        log=lambda *_: None,
    )
    assert (tmp_path / "reports" / "RESULTS.md").exists() and (tmp_path / "adapter" / "adapter_config.json").exists()
    assert (tmp_path / "reports" / "figures" / "accuracy.png").exists()
    assert "base_model: tiny-test-model" in model_card(m, "user/repo")
