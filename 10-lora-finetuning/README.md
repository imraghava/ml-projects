# LoRA Fine-Tuning: Loan Notes → Structured JSON

**Fine-tunes a small open LLM (SmolLM2-135M-Instruct) with LoRA to turn messy free-text loan notes (call-centre notes, emails, system logs) into a strict JSON record. Training runs on CPU in GitHub Actions, the adapter is published to the Hugging Face Hub, and every result is measured against the base model on writing styles the model never saw.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![PyTorch](https://img.shields.io/badge/PyTorch-CPU-ee4c2c) ![PEFT](https://img.shields.io/badge/PEFT-LoRA-purple) ![Transformers](https://img.shields.io/badge/%F0%9F%A4%97-Transformers-yellow) ![tests](https://img.shields.io/badge/tests-6%20passing-brightgreen) [![Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97%20Model-Hugging%20Face-yellow)](https://huggingface.co/imraghava/smollm2-135m-loan-notes-lora)

## 🎬 Demo

[![Demo video](demo/demo.gif)](demo/demo.mp4)

▶️ **[Watch the video (MP4)](demo/demo.mp4)** · 🤗 **[Model on Hugging Face](https://huggingface.co/imraghava/smollm2-135m-loan-notes-lora)** · 📊 **[Latest measured results](reports/RESULTS.md)**

## ▶️ Try it yourself

**Use the published adapter (2 minutes):**

```python
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

repo = "imraghava/smollm2-135m-loan-notes-lora"
tok = AutoTokenizer.from_pretrained(repo)
model = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained("HuggingFaceTB/SmolLM2-135M-Instruct"), repo)

from loraft.prompts import render_prompt          # pip install -e 10-lora-finetuning
note = "Spoke with customer re their car loan. $18,500 originally, $9,200 left at 7.9% over 48 months, 45 DPD. Self-employed; score 655."
ids = tok(render_prompt(tok, note), return_tensors="pt", add_special_tokens=False)
out = model.generate(**ids, max_new_tokens=110, do_sample=False)
print(tok.decode(out[0, ids["input_ids"].shape[1]:], skip_special_tokens=True))
```

**Reproduce the whole experiment:**

```bash
git clone https://github.com/imraghava/ml-projects.git && cd ml-projects
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e 03-smart-loan-recovery -e "10-lora-finetuning[dev]"
cd 10-lora-finetuning
pytest -q                          # 6 tests: runs the full pipeline on a tiny local model in seconds
loraft run --epochs 2 --n-eval 200 # downloads SmolLM2-135M, baseline → LoRA → evaluation (~40 min on CPU)
```

Or open **Actions → LoRA fine-tuning (project 10) → Run workflow** on GitHub: it trains, evaluates, publishes to the Hub and commits the results.

---

## In one minute (for non-technical readers)

Lenders, insurers and banks receive thousands of unstructured notes a day. Someone has to type the key facts into a system: the loan amount, the rate, how late the payment is. Big AI models can do this, but they're expensive, and the data may not be allowed to leave the building.

This project teaches a **tiny, free, open model** (135 million parameters, small enough to run on a laptop CPU) to do the job reliably. It uses **LoRA**: instead of retraining the whole model, it trains a small add-on (a few percent of the parameters) that can be swapped in and out.

The important test is **generalisation**. Two writing styles, case tickets and voicemail transcripts, were never shown during training. The model is scored on them separately, so the results show whether it learned the *task* or just memorised the *formats*.

## The task

| Input (free text, 8 writing styles) | Output (strict JSON) |
|---|---|
| `type=vehicle finance \| principal=$18.5k \| bal=9,200 USD \| apr=7.9% \| term=48m \| dpd_status=45 DPD \| emp=freelancer \| fico=655` | `{"loan_type": "auto", "loan_amount": 18500, "outstanding_balance": 9200, "interest_rate": 0.079, "term_months": 48, "days_past_due": 45, "employment_type": "self_employed", "credit_score": 655}` |

The model has to map synonyms ("vehicle finance" → `auto`, "freelancer" → `self_employed`), normalise numbers ("$18.5k" → 18500, "7.9%" → 0.079, "current on payments" → 0) and handle reordered, abbreviated or chatty text.

## Results

Measured by GitHub Actions on 200 held-out notes per test set (run 1: 500 steps in 118 minutes on CPU). The numbers are copied from [`reports/RESULTS.md`](reports/RESULTS.md), which the training workflow regenerates on every run.

| Model | Valid JSON | Field accuracy (seen styles) | Exact match (seen) | Field accuracy (**unseen** styles) | Exact match (unseen) |
|---|---:|---:|---:|---:|---:|
| Base, zero-shot | 47.0% | 29.1% | 1.0% | 8.8% | 0.0% |
| Base, one-shot example | 88.5% | 36.6% | 0.0% | 25.5% | 0.0% |
| **Base + LoRA** | **100.0%** | **99.9%** | **99.5%** | **84.5%** | **38.0%** |

LoRA trained **4.9M of 134.5M parameters (3.6%)**.

![Accuracy](reports/figures/accuracy.png)

### What the numbers say (honestly)

- **On familiar formats the task is solved:** 99.9% field accuracy and 99.5% of notes extracted perfectly, versus 29% and 1% for the base model. A worked example (one-shot) teaches the base model to *output JSON* (88.5% valid) but not to *extract correctly* (36.6%).
- **On formats it never saw, it learned the task, not just the templates.** Field accuracy rises from 8.8% to **84.5%**. Categorical fields transfer perfectly: loan type and employment type are 100%, credit score 100%, amount 97%, days past due 91.5%.
- **But there's a real generalisation gap:** only 38% of unseen notes are perfect. The weak fields are `term_months` (48%), `outstanding_balance` (61.5%) and `interest_rate` (78%). The unseen styles phrase them differently ("Term 12 months @ 15.76 percent", "Remaining balance … of an original …"), and the model sometimes swaps balance and amount. The fix is more diverse phrasings in training, or constrained decoding with field validation; the experiment measures exactly where to invest.

![Training curve](reports/figures/training_curve.png)

## How it works

```mermaid
flowchart LR
    A[Project 03 loan simulator<br/>exact ground truth] --> B[8 writing styles<br/>6 train · 2 held out]
    B --> C[Base model<br/>zero-shot & one-shot]
    B --> D[LoRA r=16 on all linear layers<br/>loss on answer tokens only]
    D --> E[Evaluate: valid JSON ·<br/>per-field accuracy · exact match]
    C --> E
    E --> F[reports/ committed by CI]
    D --> G[(Hugging Face Hub<br/>adapter + model card)]
```

- **Data:** 2,000 training notes, 200 for validation, and 2 × 300 test notes from project 03's loan generator, so every label is exact. Number formats are chosen so every note fully determines its JSON (e.g. "25.3k" only when the amount is a multiple of 100), and a test enforces it.
- **Training:** a plain PyTorch loop with PEFT. LoRA r=16, α=32, dropout 0.05 on all linear layers; AdamW with learning rate 3e-4, warm-up then linear decay, batch 8, 2 epochs. **Loss is computed only on the answer tokens**, because the prompt is masked with −100 (a test decodes the unmasked tokens and checks they're exactly the JSON).
- **Fair baseline:** the base model gets the same system prompt with the full schema, zero-shot and also **one-shot** with a worked example, so the comparison isn't against a straw man.
- **Scoring:** JSON is extracted from the reply; "$12,000", "12000" and 12000 count as equal, and 9.5 vs 0.095 for rates is normalised. Metrics are valid-JSON rate, per-field accuracy and exact match on all 8 fields.
- **Offline-testable:** the tests build a tiny Llama model and a BPE tokenizer on the fly, so the *entire* pipeline (encode → LoRA train → generate → score → report → model card) runs in about 10 seconds with no downloads.

## Project structure

```
10-lora-finetuning/
├── src/loraft/
│   ├── data.py       # loan notes in 8 styles + exact JSON targets (2 styles held out)
│   ├── prompts.py    # chat prompt, one-shot example, robust JSON parsing and scoring
│   ├── model.py      # LoRA setup, masked-loss training loop, batched greedy generation, evaluation
│   ├── pipeline.py   # baseline → train → evaluate → RESULTS.md, charts, Hub push + model card
│   └── cli.py        # loraft data | run | push
├── tests/            # 6 tests on a tiny local model (no download)
└── reports/          # metrics.json, RESULTS.md, charts (written by CI)
```

## Limitations

- The data is synthetic. It shows the method works and generalises across writing styles; real customer documents would need a labelled sample before any claim about production accuracy.
- A 135M model is chosen to train on a free CPU runner. The same code accepts any causal LM (`loraft run --base Qwen/Qwen2.5-0.5B-Instruct`), and larger models need a GPU.
- Next steps: constrained JSON decoding (grammar-guided) to guarantee valid output, merging the adapter and exporting to ONNX for in-browser inference with transformers.js.

**Tech:** PyTorch, Hugging Face Transformers, PEFT (LoRA), tokenizers, SmolLM2-135M-Instruct, GitHub Actions (CPU training), Hugging Face Hub, pytest, matplotlib.
