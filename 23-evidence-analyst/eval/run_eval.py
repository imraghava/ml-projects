"""Runs the whole evaluation and writes reports/, tableau/ and the audit log.

    python3 eval/run_eval.py              # real model (downloads Qwen2.5-1.5B-Instruct, ~3 GB, CPU is fine)
    EVAL_FAKE=1 python3 eval/run_eval.py  # quick plumbing check with a scripted stand-in model

1. Tuning on the 20 dev questions only: number of evidence items shown (k = 3, 5, 8) and the abstention threshold on
   the best BM25 score (0, 4, 6, 8). Rule fixed in advance: highest dev accuracy of the verified system, then the
   lowest unsupported-sentence rate, then the smaller k.
2. The 45 test questions, once, with every method: closed-book LLM, naive RAG and verified RAG (same k), and the
   extractive non-LLM baseline. Naive and verified RAG share the same generated text, so the difference between
   them is exactly what the verifier adds.
"""
import csv
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from evidence_analyst.audit import AuditLog  # noqa: E402
from evidence_analyst.case import load_evidence, load_questions, render  # noqa: E402
from evidence_analyst.metrics import score, summarise  # noqa: E402
from evidence_analyst.pipeline import Analyst  # noqa: E402
from evidence_analyst.verify import norm  # noqa: E402

KS, THRESHOLDS = [3, 5, 8], [0.0, 4.0, 6.0, 8.0]
CACHE = ROOT / "eval" / "generations.jsonl"


def model():
    if os.environ.get("EVAL_FAKE"):
        from evidence_analyst.llm import ScriptedModel
        return ScriptedModel([("serial", "The serial is 4C530001230521 [E006]."), ("usb device", "A SanDisk Ultra Fit was connected [E006]. It was a Kingston drive [E006].")],
                             default="Not supported by the evidence.")
    from evidence_analyst.llm import HFModel
    return HFModel()


class Cached:
    """Remembers every generation by (system, user) so tuning and re-runs never ask the model twice."""

    def __init__(self, m):
        self.m, self.name, self.store, self.new = m, m.name, {}, 0
        if CACHE.exists() and not os.environ.get("EVAL_FAKE"):
            for line in open(CACHE):
                r = json.loads(line)
                if r["model"] == m.name:
                    self.store[(r["system"], r["user"])] = r["output"]

    def __call__(self, system, user):
        key = (system, user)
        if key not in self.store:
            t = time.time()
            self.store[key] = self.m(system, user)
            self.new += 1
            if not os.environ.get("EVAL_FAKE"):
                with open(CACHE, "a") as f:
                    f.write(json.dumps({"model": self.name, "system": system, "user": user, "output": self.store[key]}) + "\n")
            print(f"  generated in {time.time() - t:.1f}s", flush=True)
        return self.store[key]


def main():
    items = load_evidence()
    questions = load_questions()
    by_id = {it["id"]: render(it) for it in items}
    corpus = norm(" ".join(by_id.values()))
    m = Cached(model())
    dev = [q for q in questions if q["split"] == "dev"]
    test = [q for q in questions if q["split"] == "test"]
    print(f"model {m.name}; {len(items)} evidence items; dev {len(dev)}, test {len(test)} questions", flush=True)

    tuning = []
    for k in KS:
        a = Analyst(items, m, k=k)
        naive = {q["id"]: a.naive_rag(q["question"]) for q in dev}
        for th in THRESHOLDS:
            a.threshold = th
            rows = [score(q, a.verified_rag(q["question"], naive[q["id"]]), corpus, by_id) for q in dev]
            s = summarise(rows)
            tuning.append({"k": k, "threshold": th, "dev_accuracy": s["accuracy"], "dev_unsupported": s["unsupported_sentence_rate"] or 0.0})
            print(f"dev k={k} threshold={th}: accuracy {s['accuracy']}%, unsupported {s['unsupported_sentence_rate']}%", flush=True)
    best = sorted(tuning, key=lambda t: (-t["dev_accuracy"], t["dev_unsupported"], t["k"], t["threshold"]))[0]
    k, th = best["k"], best["threshold"]
    print(f"chosen on dev: k={k}, threshold={th}", flush=True)

    a = Analyst(items, m, k=k, threshold=th)
    per_method = {"closed_book": [], "naive_rag": [], "verified_rag": [], "extractive": []}
    detail = []
    audit = AuditLog()
    for q in test:
        cb = a.closed_book(q["question"])
        nv = a.naive_rag(q["question"])
        vf = a.verified_rag(q["question"], nv)
        ex = a.extractive(q["question"])
        for name, r in [("closed_book", cb), ("naive_rag", nv), ("verified_rag", vf), ("extractive", ex)]:
            s = score(q, r, corpus, by_id)
            per_method[name].append(s)
            detail.append({"question_id": q["id"], "question": q["question"], "answerable": q["answerable"], "kind": q["kind"],
                           "method": name, "answer": r["answer"], **{k2: s[k2] for k2 in ["correct", "abstained", "sentences", "unsupported_sentences"]},
                           "fabricated": "; ".join(s["fabricated"]), "cited": " ".join(s["cited"]), "cited_correct": s["cite_correct"], "gold": " ".join(q["gold"])})
        shown = [it for it in items if it["id"] in vf.get("shown", [])]
        audit.add(q["question"], vf["answer"], shown, m.name, {"k": k, "threshold": th, "decoding": "greedy"}, vf["report"], when="2026-12-29T00:00:00Z")
    ok, _ = audit.verify()
    summary = {name: summarise(rows) for name, rows in per_method.items()}
    for name, s in summary.items():
        print(name, s, flush=True)

    # examples where the verifier removed something
    examples = []
    for q in test:
        nv = a.naive_rag(q["question"])
        vf = a.verified_rag(q["question"], nv)
        removed = [r for r in vf["report"] if r.get("verdict") == "removed"]
        if removed and len(examples) < 4:
            examples.append({"question": q["question"], "naive": nv["raw"], "verified": vf["answer"], "removed": [{"sentence": r["sentence"], "reason": r["reason"]} for r in removed]})

    results = {
        "model": m.name, "decoding": "greedy (no sampling)",
        "case": {"evidence_items": len(items), "questions": len(questions), "dev": len(dev), "test": len(test),
                 "test_answerable": sum(q["answerable"] for q in test), "test_unanswerable": sum(not q["answerable"] for q in test)},
        "tuning": tuning, "chosen": {"k": k, "threshold": th}, "test": summary, "examples": examples,
        "audit": {"records": len(audit.records), "chain_verified": ok, "last_hash": audit.records[-1]["hash"]},
        "new_generations_this_run": m.new,
    }
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "tableau").mkdir(exist_ok=True)
    (ROOT / "reports" / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    with open(ROOT / "reports" / "audit_log.jsonl", "w") as f:
        for r in audit.records:
            f.write(json.dumps(r) + "\n")
    with open(ROOT / "tableau" / "per_question.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(detail[0].keys()))
        w.writeheader()
        w.writerows(detail)
    labels = {"closed_book": "LLM alone (closed book)", "naive_rag": "RAG with citations", "verified_rag": "RAG + citation verifier", "extractive": "Best evidence item (no LLM)"}
    with open(ROOT / "tableau" / "methods.csv", "w", newline="") as f:
        cols = list(next(iter(summary.values())).keys())
        w = csv.writer(f)
        w.writerow(["method"] + cols)
        for name, s in summary.items():
            w.writerow([labels[name]] + [s[c] for c in cols])

    def fmt(v):
        return "n/a" if v is None else f"{v:.1f}%"
    md = ["# Results (written by eval/run_eval.py)", "",
          f"Model: {m.name}, greedy decoding. Case: {len(items)} evidence items. Test: {len(test)} questions "
          f"({results['case']['test_answerable']} answerable, {results['case']['test_unanswerable']} not answerable from the evidence).", "",
          f"Chosen on the {len(dev)} dev questions: k = {k} evidence items shown, abstain when the best BM25 score is below {th}.", "",
          "| Method | Accuracy | Answerable right | Unanswerable: abstained | Wrong answers given | Answers with a fabricated detail | Unsupported sentences | Citation precision | Citation recall |",
          "|---|---|---|---|---|---|---|---|---|"]
    for name, s in summary.items():
        md.append(f"| {labels[name]} | {fmt(s['accuracy'])} | {fmt(s['answerable_accuracy'])} | {fmt(s['unanswerable_abstained'])} | {fmt(s['wrong_answers_given'])} | "
                  f"{fmt(s['answers_with_fabrication'])} | {fmt(s['unsupported_sentence_rate'])} | {fmt(s['citation_precision'])} | {fmt(s['citation_recall'])} |")
    md += ["", "## Dev tuning", "", "| k | Threshold | Dev accuracy | Dev unsupported sentences |", "|---|---|---|---|"]
    md += [f"| {t['k']} | {t['threshold']} | {t['dev_accuracy']:.1f}% | {t['dev_unsupported']:.1f}% |" for t in tuning]
    md += ["", f"Audit log: {len(audit.records)} hash-chained records, chain verified: {ok}."]
    (ROOT / "reports" / "RESULTS.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
