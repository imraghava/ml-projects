# Results: HuggingFaceTB/SmolLM2-135M-Instruct + LoRA

_Generated automatically by CI on 2026-12-12T20:56:09+00:00 (x86_64 CPU, torch 2.15.0+cpu)._

| Model | Valid JSON | Field accuracy (seen styles) | Exact match (seen) | Field accuracy (unseen styles) | Exact match (unseen) |
|---|---:|---:|---:|---:|---:|
| Base, zero-shot | 47.0% | 29.1% | 1.0% | 8.8% | 0.0% |
| Base, one-shot example | 88.5% | 36.6% | 0.0% | 25.5% | 0.0% |
| **Base + LoRA (zero-shot)** | 100.0% | 99.9% | 99.5% | 84.5% | 38.0% |

LoRA trained **4,884,480** parameters (3.631% of 134,515,008) for 500 steps in 117.9 minutes on CPU. Final validation loss 0.0005.

Per-field accuracy after fine-tuning (unseen styles): loan_type 100.0%, loan_amount 97.0%, outstanding_balance 61.5%, interest_rate 78.0%, term_months 48.0%, days_past_due 91.5%, employment_type 100.0%, credit_score 100.0%

![Training curve](figures/training_curve.png)

![Accuracy](figures/accuracy.png)
