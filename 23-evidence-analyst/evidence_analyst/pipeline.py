"""The three ways of answering that are compared, plus a non-LLM baseline.

closed_book:  the model answers from what it knows (no evidence): shows what an LLM invents.
naive_rag:    BM25 finds the k most relevant evidence items; the model answers from them with citations.
verified_rag: the same answer, then the citation verifier keeps only sentences backed by what they cite, and the
              system abstains when even the best evidence match is weak (score below a threshold chosen on dev).
extractive:   no LLM: returns the best-matching evidence item itself.
"""
from .case import render
from .retrieval import BM25
from .verify import ABSTAIN, verify

SYSTEM_RAG = ("You are a careful digital forensic analyst. Answer the question using ONLY the evidence items provided. "
              "Write one to three short sentences. End every sentence with the ID of the evidence it relies on in square "
              "brackets, for example [E012]. Copy times, file names, IDs and numbers exactly as written in the evidence. "
              f"If the evidence does not contain the answer, reply exactly: {ABSTAIN}")
SYSTEM_CLOSED = ("You are a careful digital forensic analyst working on case HD-2026-0417 (suspected theft of the 'Kestrel' "
                 "design files at Halvorsen Dynamics). Answer the question in one to three short sentences. "
                 f"If you do not know, reply exactly: {ABSTAIN}")


class Analyst:
    def __init__(self, items, model, k=5, threshold=0.0):
        self.items = items
        self.by_id = {it["id"]: render(it) for it in items}
        self.index = BM25(items)
        self.model, self.k, self.threshold = model, k, threshold

    def retrieve(self, question):
        return self.index.search(question, self.k)

    def rag_prompt(self, question, hits):
        ev = "\n".join(render(it) for it, _ in hits)
        return f"Evidence:\n{ev}\n\nQuestion: {question}"

    def closed_book(self, question):
        return {"answer": self.model(SYSTEM_CLOSED, f"Question: {question}"), "shown": [], "report": []}

    def naive_rag(self, question, hits=None):
        hits = hits if hits is not None else self.retrieve(question)
        if not hits:
            return {"answer": ABSTAIN, "shown": [], "report": [], "raw": ABSTAIN}
        raw = self.model(SYSTEM_RAG, self.rag_prompt(question, hits))
        return {"answer": raw, "raw": raw, "shown": [it["id"] for it, _ in hits], "top_score": hits[0][1], "report": []}

    def verified_rag(self, question, naive=None):
        naive = naive or self.naive_rag(question)
        if not naive["shown"] or naive.get("top_score", 0) < self.threshold:
            return {**naive, "answer": ABSTAIN, "report": [{"sentence": "", "verdict": "abstained", "reason": "no strong evidence match", "cites": [], "atoms": []}]}
        final, report = verify(naive["raw"], set(naive["shown"]), self.by_id)
        return {**naive, "answer": final, "report": report}

    def extractive(self, question):
        hits = self.retrieve(question)
        if not hits or hits[0][1] < self.threshold:
            return {"answer": ABSTAIN, "shown": [], "report": []}
        it = hits[0][0]
        from .verify import sentences
        return {"answer": " ".join(f"{x.rstrip('.')}. [{it['id']}]" for x in sentences(it["text"])), "shown": [it["id"]], "report": []}
