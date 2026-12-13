"""LoRA training and evaluation with plain PyTorch + PEFT (no Trainer magic, CPU friendly)."""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

from .data import FIELDS
from .prompts import field_scores, parse, render_prompt, to_json


@dataclass
class TrainConfig:
    epochs: float = 2.0
    lr: float = 3e-4
    batch_size: int = 8
    max_len: int = 384
    lora_r: int = 16
    lora_alpha: int = 32
    lora_dropout: float = 0.05
    warmup_steps: int = 20
    eval_every: int = 50
    seed: int = 0
    max_steps: int | None = None


@dataclass
class History:
    step: list[int] = field(default_factory=list)
    train_loss: list[float] = field(default_factory=list)
    val_step: list[int] = field(default_factory=list)
    val_loss: list[float] = field(default_factory=list)
    seconds: float = 0.0


def load_base(model_id: str):
    tok = AutoTokenizer.from_pretrained(model_id)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.float32)
    return tok, model


def add_lora(model, cfg: TrainConfig):
    lora = LoraConfig(
        r=cfg.lora_r,
        lora_alpha=cfg.lora_alpha,
        lora_dropout=cfg.lora_dropout,
        target_modules="all-linear",
        task_type="CAUSAL_LM",
    )
    return get_peft_model(model, lora)


def encode(tok, row: dict, max_len: int) -> dict:
    """Tokenise prompt + answer; loss only on the answer tokens (prompt labels are -100)."""
    prompt = render_prompt(tok, row["text"])
    answer = to_json(row["target"]) + (tok.eos_token or "")
    p_ids = tok(prompt, add_special_tokens=False)["input_ids"]
    a_ids = tok(answer, add_special_tokens=False)["input_ids"]
    ids = (p_ids + a_ids)[:max_len]
    labels = ([-100] * len(p_ids) + a_ids)[:max_len]
    return {"input_ids": ids, "labels": labels}


def collate(batch: list[dict], pad_id: int) -> dict:
    n = max(len(b["input_ids"]) for b in batch)
    ids = torch.full((len(batch), n), pad_id)
    labels = torch.full((len(batch), n), -100)
    mask = torch.zeros((len(batch), n), dtype=torch.long)
    for i, b in enumerate(batch):
        L = len(b["input_ids"])
        ids[i, :L], labels[i, :L], mask[i, :L] = torch.tensor(b["input_ids"]), torch.tensor(b["labels"]), 1
    return {"input_ids": ids, "labels": labels, "attention_mask": mask}


@torch.no_grad()
def mean_loss(model, encoded: list[dict], pad_id: int, batch_size: int) -> float:
    model.eval()
    total, n = 0.0, 0
    for i in range(0, len(encoded), batch_size):
        batch = collate(encoded[i : i + batch_size], pad_id)
        total += model(**batch).loss.item() * len(encoded[i : i + batch_size])
        n += len(encoded[i : i + batch_size])
    model.train()
    return total / max(n, 1)


def train(model, tok, train_rows: list[dict], val_rows: list[dict], cfg: TrainConfig, log=print) -> History:
    torch.manual_seed(cfg.seed)
    random.seed(cfg.seed)
    enc_train = [encode(tok, r, cfg.max_len) for r in train_rows]
    enc_val = [encode(tok, r, cfg.max_len) for r in val_rows]
    steps_per_epoch = math.ceil(len(enc_train) / cfg.batch_size)
    total = cfg.max_steps or int(steps_per_epoch * cfg.epochs)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=cfg.lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / cfg.warmup_steps) * max(0.0, 1 - s / max(total, 1))
    )
    hist, start, step = History(), time.perf_counter(), 0
    model.train()
    while step < total:
        order = list(range(len(enc_train)))
        random.shuffle(order)
        for i in range(0, len(order), cfg.batch_size):
            batch = collate([enc_train[j] for j in order[i : i + cfg.batch_size]], tok.pad_token_id)
            loss = model(**batch).loss
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            opt.zero_grad()
            step += 1
            hist.step.append(step)
            hist.train_loss.append(round(loss.item(), 4))
            if step % cfg.eval_every == 0 or step == total:
                vl = mean_loss(model, enc_val, tok.pad_token_id, cfg.batch_size)
                hist.val_step.append(step)
                hist.val_loss.append(round(vl, 4))
                log(f"step {step}/{total}  train {loss.item():.3f}  val {vl:.3f}  {time.perf_counter() - start:.0f}s")
            if step >= total:
                break
    hist.seconds = round(time.perf_counter() - start, 1)
    model.eval()
    return hist


@torch.no_grad()
def generate(
    model, tok, notes: list[str], one_shot: bool = False, max_new_tokens: int = 110, batch_size: int = 8
) -> list[str]:
    tok.padding_side = "left"
    outs = []
    for i in range(0, len(notes), batch_size):
        prompts = [render_prompt(tok, n, one_shot) for n in notes[i : i + batch_size]]
        enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False)
        gen = model.generate(
            **enc,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            pad_token_id=tok.pad_token_id,
            eos_token_id=tok.eos_token_id,
        )
        outs += tok.batch_decode(gen[:, enc["input_ids"].shape[1] :], skip_special_tokens=True)
    tok.padding_side = "right"
    return outs


def evaluate(model, tok, rows: list[dict], one_shot: bool = False, batch_size: int = 8) -> dict:
    start = time.perf_counter()
    texts = generate(model, tok, [r["text"] for r in rows], one_shot=one_shot, batch_size=batch_size)
    seconds = time.perf_counter() - start
    preds = [parse(t) for t in texts]
    scores = [field_scores(p, r["target"]) for p, r in zip(preds, rows, strict=True)]
    per_field = {k: round(100 * sum(s[k] for s in scores) / len(rows), 1) for k in FIELDS}
    return {
        "valid_json_pct": round(100 * sum(p is not None for p in preds) / len(rows), 1),
        "field_accuracy_pct": round(sum(per_field.values()) / len(FIELDS), 1),
        "exact_match_pct": round(100 * sum(all(s.values()) for s in scores) / len(rows), 1),
        "per_field_pct": per_field,
        "ms_per_note": round(1000 * seconds / len(rows), 1),
        "examples": [{"note": r["text"], "output": t} for r, t in list(zip(rows, texts, strict=True))[:3]],
    }
