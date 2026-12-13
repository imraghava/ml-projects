"""Render demo.mp4 / demo.gif for project 02 from the CI-measured reports/metrics.json."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))

from videokit import (  # noqa: E402
    AMBER, BLUE, GRAY, GREEN, RED, SKY, WHITE, bars_scene, bullets_scene, chips_scene, figure_scene, flow_scene,
    main, outro_scene, stats_scene, terminal_scene, title_scene,
)

M = json.load(open(os.path.join(HERE, "..", "reports", "metrics.json")))
FIG = os.path.join(HERE, "..", "reports", "figures")
B0, B1, L = M["base"]["zero_shot"], M["base"]["one_shot"], M["lora"]
P, T = M["parameters"], M["training"]
ex = L["unseen"]["examples"][0]


def wrap(s, n=96):
    words, lines, cur = s.replace("\n", " ").split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur]


note_lines = wrap(ex["note"])[:3]
out_lines = wrap(ex["output"], 96)[:3]

SCENES = [
    ("01_title", title_scene("PORTFOLIO PROJECT 02  ·  GENERATIVE AI", "LoRA Fine-Tuning",
                             ["A 135M-parameter open model learns to turn messy loan notes",
                              "into strict JSON, trained on a free CPU in GitHub Actions."]), 5),
    ("02_problem", bullets_scene("THE PROBLEM", "Unstructured notes, structured systems", [
        ("Thousands of call notes, emails and logs a day need keying into systems", AMBER),
        ("Large hosted LLMs cost money, and data may not leave the building", RED),
        ("A tiny open model can run anywhere, but out of the box it can't do the task", AMBER),
        ("Real test: writing styles it has never seen", BLUE),
    ], "So: fine-tune a small add-on (LoRA), and measure honestly."), 7),
    ("03_flow", flow_scene("PIPELINE", "Data → baseline → LoRA → evaluation → Hub", [
        ("Synthetic notes", "8 writing styles, exact labels\n(2 styles held out)", WHITE),
        ("Fair baseline", "same schema prompt,\nzero-shot and one-shot", WHITE),
        ("LoRA", f"r=16 on all linear layers\n{P['trainable_pct']}% of parameters", AMBER),
        ("Masked loss", "learn the answer,\nnot the prompt", WHITE),
        ("Evaluate", "valid JSON · per field ·\nexact match", WHITE),
        ("Publish", "adapter + model card\nto Hugging Face Hub", GREEN),
    ]), 7),
    ("04_example", terminal_scene("UNSEEN WRITING STYLE", "A note format the model never trained on", [
        (0.4, "out", "INPUT"),
        *[(0.8 + 0.3 * i, "out", ln) for i, ln in enumerate(note_lines)],
        (2.4, "ok", "OUTPUT (base + LoRA)"),
        *[(2.8 + 0.3 * i, "ok", ln) for i, ln in enumerate(out_lines)],
    ], "Synonyms, number formats and field order are all normalised"), 8),
    ("05_acc", bars_scene("RESULTS · UNSEEN STYLES", "Field accuracy on writing styles never seen in training",
                          f"{M['data']['test_unseen']} test notes (200 scored) · 8 fields each", [
                              ("Base, zero-shot", B0["unseen"]["field_accuracy_pct"], GRAY),
                              ("Base, one-shot example", B1["unseen"]["field_accuracy_pct"], SKY),
                              ("Base + LoRA", L["unseen"]["field_accuracy_pct"], GREEN),
                          ], lambda v: f"{v:.1f}%", 100,
                          (f"{L['unseen']['exact_match_pct']:.0f}%", "of unseen notes perfectly extracted (all 8 fields)",
                           f"base model, zero-shot: {B0['unseen']['exact_match_pct']:.0f}%")), 8),
    ("06_curve", figure_scene("TRAINING", f"{T['steps']} steps on a CPU in {T['seconds'] / 60:.0f} minutes",
                              [os.path.join(FIG, "training_curve.png")],
                              f"Only {P['trainable_lora']:,} of {P['total']:,} parameters trained "
                              f"({P['trainable_pct']:.1f}%)", 420), 6),
    ("07_stats", stats_scene("HEADLINE", "Small model, specialised by a small add-on", [
        (f"{L['seen']['valid_json_pct']:.0f}%", "valid JSON\n(seen styles)", GREEN),
        (f"{L['seen']['field_accuracy_pct']:.1f}%", "field accuracy\n(seen styles)", GREEN),
        (f"{L['unseen']['field_accuracy_pct']:.1f}%", "field accuracy\n(unseen styles)", BLUE),
        (f"{P['trainable_pct']:.1f}%", "of parameters\ntrained", AMBER),
    ], "Trained and evaluated by GitHub Actions; adapter on the Hugging Face Hub."), 6),
    ("08_stack", chips_scene("TECH", "How it's built", [
        ("PyTorch", BLUE), ("Transformers", BLUE), ("PEFT · LoRA", BLUE), ("SmolLM2-135M", BLUE),
        ("Masked-loss training", GREEN), ("Held-out styles", GREEN), ("Field-level scoring", GREEN),
        ("Fair baselines", GREEN), ("CPU training in CI", AMBER), ("Hugging Face Hub", AMBER),
        ("Tiny-model tests", AMBER), ("Model card", AMBER),
    ], ["Whole pipeline tested offline in seconds on a tiny random model",
        "Results regenerated and committed by CI, never hand-edited",
        "Ties to Intelligent Document Processing: notes → structured records"]), 7),
    ("09_outro", outro_scene([
        "pip install -e 03-smart-loan-recovery -e 02-lora-finetuning",
        "cd 02-lora-finetuning && loraft run --epochs 2",
        "# or GitHub: Actions → LoRA fine-tuning → Run workflow",
    ], [("huggingface.co/imraghava/smollm2-135m-loan-notes-lora", AMBER),
        ("github.com/imraghava/ml-projects/tree/main/02-lora-finetuning", BLUE)]), 6),
]

if __name__ == "__main__":
    main(SCENES, HERE, "LoRA Fine-Tuning")
