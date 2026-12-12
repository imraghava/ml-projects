"""End to end: data → baseline (zero- and one-shot) → LoRA training → evaluation → report → (Hub)."""

from __future__ import annotations

import json
import platform
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import torch  # noqa: E402

from .data import FIELDS, build, load  # noqa: E402
from .model import TrainConfig, add_lora, evaluate, load_base, train  # noqa: E402


def run_all(
    base_id: str,
    out_dir: str | Path = ".",
    cfg: TrainConfig | None = None,
    n_eval: int = 300,
    model=None,
    tok=None,
    log=print,
) -> dict:
    cfg = cfg or TrainConfig()
    out = Path(out_dir)
    data_dir, rep, adapter_dir = out / "data", out / "reports", out / "adapter"
    (rep / "figures").mkdir(parents=True, exist_ok=True)
    sizes = build(data_dir)
    tr, va = load(data_dir / "train.jsonl"), load(data_dir / "val.jsonl")
    seen, unseen = load(data_dir / "test_seen.jsonl")[:n_eval], load(data_dir / "test_unseen.jsonl")[:n_eval]
    if model is None:
        tok, model = load_base(base_id)
    n_params = sum(p.numel() for p in model.parameters())

    log("evaluating base model (zero-shot and one-shot)…")
    base = {
        "zero_shot": {"seen": evaluate(model, tok, seen), "unseen": evaluate(model, tok, unseen)},
        "one_shot": {
            "seen": evaluate(model, tok, seen, one_shot=True),
            "unseen": evaluate(model, tok, unseen, one_shot=True),
        },
    }
    model = add_lora(model, cfg)
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    log(f"training LoRA: {trainable:,} trainable of {n_params:,} parameters ({100 * trainable / n_params:.2f}%)")
    hist = train(model, tok, tr, va, cfg, log=log)
    log("evaluating fine-tuned model…")
    tuned = {"seen": evaluate(model, tok, seen), "unseen": evaluate(model, tok, unseen)}
    model.save_pretrained(adapter_dir)
    tok.save_pretrained(adapter_dir)

    metrics = {
        "base_model": base_id,
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "hardware": f"{platform.machine()} CPU, torch {torch.__version__}",
        "data": sizes,
        "fields": FIELDS,
        "train_config": asdict(cfg),
        "parameters": {
            "total": n_params,
            "trainable_lora": trainable,
            "trainable_pct": round(100 * trainable / n_params, 3),
        },
        "training": {
            "seconds": hist.seconds,
            "steps": hist.step[-1],
            "final_train_loss": hist.train_loss[-1],
            "val_loss": hist.val_loss[-1],
        },
        "base": base,
        "lora": tuned,
        "history": {
            "step": hist.step,
            "train_loss": hist.train_loss,
            "val_step": hist.val_step,
            "val_loss": hist.val_loss,
        },
    }
    (rep / "metrics.json").write_text(json.dumps(metrics, indent=2))
    (rep / "RESULTS.md").write_text(results_markdown(metrics))
    plot(metrics, rep / "figures")
    return metrics


def _row(name, m):
    return (
        f"| {name} | {m['seen']['valid_json_pct']}% | {m['seen']['field_accuracy_pct']}% | "
        f"{m['seen']['exact_match_pct']}% | {m['unseen']['field_accuracy_pct']}% | "
        f"{m['unseen']['exact_match_pct']}% |"
    )


def results_markdown(m: dict) -> str:
    lines = [
        f"# Results: {m['base_model']} + LoRA",
        "",
        f"_Generated automatically by CI on {m['run_at']} ({m['hardware']})._",
        "",
        "| Model | Valid JSON | Field accuracy (seen styles) | Exact match (seen) | "
        "Field accuracy (unseen styles) | Exact match (unseen) |",
        "|---|---:|---:|---:|---:|---:|",
        _row("Base, zero-shot", m["base"]["zero_shot"]),
        _row("Base, one-shot example", m["base"]["one_shot"]),
        _row("**Base + LoRA (zero-shot)**", m["lora"]),
        "",
        f"LoRA trained **{m['parameters']['trainable_lora']:,}** parameters "
        f"({m['parameters']['trainable_pct']}% of {m['parameters']['total']:,}) for {m['training']['steps']} steps "
        f"in {m['training']['seconds'] / 60:.1f} minutes on CPU. Final validation loss {m['training']['val_loss']}.",
        "",
        "Per-field accuracy after fine-tuning (unseen styles): "
        + ", ".join(f"{k} {v}%" for k, v in m["lora"]["unseen"]["per_field_pct"].items()),
        "",
        "![Training curve](figures/training_curve.png)",
        "",
        "![Accuracy](figures/accuracy.png)",
    ]
    return "\n".join(lines) + "\n"


def plot(m: dict, fig_dir: Path) -> None:
    h = m["history"]
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.plot(h["step"], h["train_loss"], color="#93c5fd", lw=1, label="train loss (per batch)")
    ax.plot(h["val_step"], h["val_loss"], "o-", color="#2563eb", lw=2, label="validation loss")
    ax.set_xlabel("step")
    ax.set_ylabel("cross-entropy on answer tokens")
    ax.set_title("LoRA training", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(fig_dir / "training_curve.png", dpi=150)
    plt.close(fig)

    groups = [
        ("Base\nzero-shot", m["base"]["zero_shot"]),
        ("Base\none-shot", m["base"]["one_shot"]),
        ("Base + LoRA", m["lora"]),
    ]
    fig, ax = plt.subplots(figsize=(7.5, 3.8))
    x = range(len(groups))
    for off, key, col, lab in ((-0.2, "seen", "#2563eb", "seen styles"), (0.2, "unseen", "#f59e0b", "unseen styles")):
        vals = [g[1][key]["field_accuracy_pct"] for g in groups]
        bars = ax.bar([i + off for i in x], vals, 0.38, color=col, label=lab)
        for b, v in zip(bars, vals, strict=True):
            ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.0f}%", ha="center", fontsize=9)
    ax.set_xticks(list(x), [g[0] for g in groups])
    ax.set_ylim(0, 110)
    ax.set_ylabel("field accuracy")
    ax.set_title("Extraction accuracy before and after LoRA", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(fig_dir / "accuracy.png", dpi=150)
    plt.close(fig)


def push_to_hub(adapter_dir: str | Path, reports_dir: str | Path, repo_id: str, token: str) -> str:
    from huggingface_hub import HfApi

    m = json.loads((Path(reports_dir) / "metrics.json").read_text())
    card = model_card(m, repo_id)
    (Path(adapter_dir) / "README.md").write_text(card)
    for f in ("metrics.json", "RESULTS.md"):
        (Path(adapter_dir) / f).write_text((Path(reports_dir) / f).read_text())
    api = HfApi(token=token)
    api.create_repo(repo_id, repo_type="model", exist_ok=True)
    api.upload_folder(
        folder_path=str(adapter_dir),
        repo_id=repo_id,
        repo_type="model",
        commit_message="LoRA adapter trained by GitHub Actions",
    )
    figs = Path(reports_dir) / "figures"
    if figs.exists():
        api.upload_folder(folder_path=str(figs), path_in_repo="figures", repo_id=repo_id, repo_type="model")
    return f"https://huggingface.co/{repo_id}"


def model_card(m: dict, repo_id: str) -> str:
    lora = m["lora"]
    base0 = m["base"]["zero_shot"]
    b_acc_u, l_acc_u = base0["unseen"]["field_accuracy_pct"], lora["unseen"]["field_accuracy_pct"]
    b_em_u, l_em_u = base0["unseen"]["exact_match_pct"], lora["unseen"]["exact_match_pct"]
    return f"""---
base_model: {m["base_model"]}
library_name: peft
license: apache-2.0
tags:
  - lora
  - information-extraction
  - json
  - finance
pipeline_tag: text-generation
---

# Loan-note → JSON extractor (LoRA on {m["base_model"].split("/")[-1]})

A LoRA adapter that turns free-text loan notes (call notes, emails, system logs) into a strict JSON
record with {len(m["fields"])} fields: {", ".join(m["fields"])}.

| | Base (zero-shot) | **Base + this adapter** |
|---|---:|---:|
| Valid JSON (seen styles) | {base0["seen"]["valid_json_pct"]}% | **{lora["seen"]["valid_json_pct"]}%** |
| Field accuracy (seen styles) | {base0["seen"]["field_accuracy_pct"]}% | **{lora["seen"]["field_accuracy_pct"]}%** |
| Field accuracy (**unseen** writing styles) | {b_acc_u}% | **{l_acc_u}%** |
| Exact match, all fields (unseen styles) | {b_em_u}% | **{l_em_u}%** |

Trained {m["parameters"]["trainable_lora"]:,} parameters ({m["parameters"]["trainable_pct"]}%) for
{m["training"]["steps"]} steps on CPU in GitHub Actions ({m["training"]["seconds"] / 60:.1f} min). Data is
synthetic (generated from a loan-portfolio simulator), so these figures show the method works; they are
not a claim about real customer documents.

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer
tok = AutoTokenizer.from_pretrained("{repo_id}")
model = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained("{m["base_model"]}"), "{repo_id}")
```

Code, data generator and evaluation: https://github.com/imraghava/ml-projects/tree/main/10-lora-finetuning
"""
