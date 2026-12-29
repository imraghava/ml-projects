"""Scoring answers against the gold facts and gold evidence. Everything is automatic and deterministic."""
import re

from .verify import atoms, citations, is_abstention, norm, sentences


def score(q, result, corpus_norm, by_id):
    ans = result["answer"]
    abstained = is_abstention(ans)
    if q["answerable"]:
        correct = (not abstained) and all(norm(f) in norm(ans) for f in q["facts"])
    else:
        correct = abstained
    cited = sorted(set(citations(ans)))
    gold = set(q["gold"])
    sents = [] if abstained else [s for s in sentences(ans) if re.sub(r"\[E\d{3}.*?\]", "", s).strip(" .")]
    fabricated = [a for s in sents for _, a in atoms(s) if norm(a) not in corpus_norm]
    unsupported = 0
    for s in sents:
        cs = citations(s)
        ev = " ".join(norm(by_id[c]) for c in cs if c in by_id)
        if not cs or any(norm(a) not in ev for _, a in atoms(s)):
            unsupported += 1
    return {
        "id": q["id"], "answerable": q["answerable"], "correct": correct, "abstained": abstained,
        "cited": cited, "cite_correct": len(set(cited) & gold), "gold": len(gold),
        "sentences": len(sents), "unsupported_sentences": unsupported, "fabricated": fabricated,
    }


def summarise(rows):
    ans = [r for r in rows if r["answerable"]]
    una = [r for r in rows if not r["answerable"]]
    answered = [r for r in rows if not r["abstained"]]
    cited_rows = [r for r in ans if r["cited"]]
    n_sent = sum(r["sentences"] for r in rows)

    def pct(a, b):
        return round(100 * a / b, 1) if b else None

    return {
        "questions": len(rows),
        "accuracy": pct(sum(r["correct"] for r in rows), len(rows)),
        "answerable_accuracy": pct(sum(r["correct"] for r in ans), len(ans)),
        "unanswerable_abstained": pct(sum(r["abstained"] for r in una), len(una)),
        "answerable_abstained": pct(sum(r["abstained"] for r in ans), len(ans)),
        "answers_with_fabrication": pct(sum(1 for r in answered if r["fabricated"]), len(answered)),
        "unsupported_sentence_rate": pct(sum(r["unsupported_sentences"] for r in rows), n_sent),
        "citation_precision": pct(sum(r["cite_correct"] for r in cited_rows), sum(len(r["cited"]) for r in cited_rows)),
        "citation_recall": pct(sum(r["cite_correct"] for r in ans), sum(r["gold"] for r in ans)),
        "wrong_answers_given": pct(sum(1 for r in rows if not r["correct"] and not r["abstained"]), len(rows)),
    }
