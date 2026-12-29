"""A tamper-evident audit log: every answer is recorded with what it was based on, and each record carries the
SHA-256 of the record before it (a hash chain), so changing or deleting any past record breaks the chain."""
import hashlib
import json
import time


class AuditLog:
    def __init__(self):
        self.records = []

    @staticmethod
    def _digest(rec):
        body = {k: v for k, v in rec.items() if k != "hash"}
        return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

    def add(self, question, answer, evidence, model, settings, report, when=None):
        rec = {
            "n": len(self.records) + 1,
            "time": when or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "question": question,
            "answer": answer,
            "evidence": [{"id": e["id"], "sha256": e["sha256"]} for e in evidence],
            "model": model,
            "settings": settings,
            "removed_sentences": sum(1 for r in report if r.get("verdict") == "removed"),
            "prev": self.records[-1]["hash"] if self.records else "0" * 64,
        }
        rec["hash"] = self._digest(rec)
        self.records.append(rec)
        return rec

    def verify(self):
        prev = "0" * 64
        for r in self.records:
            if r["prev"] != prev or self._digest(r) != r["hash"]:
                return False, r["n"]
            prev = r["hash"]
        return True, None
