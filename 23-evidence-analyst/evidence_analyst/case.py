"""Loading the case file and showing evidence the same way to the model, the verifier and the page."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_evidence(path=None):
    items = [json.loads(line) for line in open(path or ROOT / "case" / "evidence.jsonl")]
    for it in items:
        if hashlib.sha256(it["text"].encode()).hexdigest() != it["sha256"]:
            raise ValueError(f"evidence {it['id']} does not match its SHA-256: the case file was changed")
    return items


def load_questions(path=None):
    return json.loads(open(path or ROOT / "case" / "questions.json").read())


def render(it):
    """One evidence item as one line: [E012] 2026-04-15 23:05 | FS-01 audit log | text"""
    return f"[{it['id']}] {it['time']} | {it['source']} | {it['text']}"
