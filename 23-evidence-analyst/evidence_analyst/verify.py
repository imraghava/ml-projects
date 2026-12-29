"""The citation verifier: the part that makes answers auditable.

Every sentence of an answer must cite evidence ([E012]) that was actually shown to the model, and every checkable
detail in the sentence (times, dates, IP addresses, hashes, IDs, file names, sizes, serial numbers, e-mail
addresses, domains and people's names) must appear in the evidence it cites. Sentences that fail are removed and
listed with the reason. If nothing survives, the answer becomes "Not supported by the evidence."
"""
import re

ABSTAIN = "Not supported by the evidence."
CITE = re.compile(r"\[(E\d{3}(?:\s*[,;]\s*E\d{3})*)\]")
ATOMS = [
    ("ip", re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")),
    ("hash", re.compile(r"\b[0-9a-f]{16,64}\b", re.I)),
    ("date", re.compile(r"\b\d{4}-\d{2}-\d{2}\b")),
    ("time", re.compile(r"\b\d{1,2}:\d{2}\b")),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")),
    ("id", re.compile(r"\b[A-Za-z]{2,}-\d[\d-]*\b")),
    ("file", re.compile(r"\b[\w-]+\.(?:step|zip|xlsx|docx|pdf|bin|E01|exe)\b", re.I)),
    ("domain", re.compile(r"\b(?:[a-z0-9-]+\.)+(?:net|com|org|example|io)\b", re.I)),
    ("size", re.compile(r"\b\d+(?:\.\d+)?\s?(?:GB|MB|KB)\b")),
    ("serial", re.compile(r"\b(?=[0-9A-Z]*\d)[0-9A-Z]{10,}\b")),
    ("number", re.compile(r"\b\d{4,}\b")),
    ("name", re.compile(r"\b[A-Z][a-z]+ (?:[A-Z][a-z]+)\b")),
]
NAME_STOP = {"Not Supported", "The Kestrel", "Building B", "Senior Avionics", "Avionics Lead", "Event Logon"}
# Capitalised words that are ordinary English, not names to check.
COMMON = set("""The This That These Those It Its He She They Her His Their There Then When Where Which Who What Why How
A An And Or But If On At In Of To For From By With As After Before During Between Yes No Not None Also According Based
Evidence Event User Users File Files Folder Drive Device Account Ticket Alert Building Mail Body Subject Security Log Logs
Successful Failed Three Two One Six First Second Note Notes Image Laptop Exception Approved Engineering Manager Senior
Lead Role Thanks Please Kestrel Wednesday Thursday Friday Monday Tuesday Saturday Sunday April March May June Legal IT
""".split())


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def sentences(text):
    text = text.strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\[(\"'])|\n+", text)
    return [p.strip(" -*\t") for p in parts if p and p.strip(" -*\t")]


def citations(sentence):
    ids = []
    for m in CITE.finditer(sentence):
        ids += re.findall(r"E\d{3}", m.group(1))
    return ids


def atoms(sentence):
    plain = CITE.sub(" ", sentence)
    found = []
    for kind, rx in ATOMS:
        for m in rx.finditer(plain):
            a = m.group(0)
            if kind == "name" and a in NAME_STOP:
                continue
            if not any(norm(a) in norm(x) for _, x in found):
                found.append((kind, a))
    # single capitalised words after the first word of the sentence (brands, people, places): "Kingston", "Varga"
    words = list(re.finditer(r"[A-Za-z][A-Za-z'-]*", plain))
    for w in words[1:]:
        a = w.group(0)
        if re.fullmatch(r"[A-Z][a-z]{2,}", a) and a not in COMMON and not any(norm(a) in norm(x) for _, x in found):
            found.append(("proper", a))
    return found


def is_abstention(text):
    return "not supported by the evidence" in text.lower() or not text.strip()


def verify(answer, shown, by_id):
    """answer: model text. shown: ids of evidence the model was given. by_id: rendered evidence text by id.

    Returns (final answer, report). The report lists every sentence with its citations, checked details and verdict.
    """
    report = []
    kept = []
    if is_abstention(answer):
        return ABSTAIN, [{"sentence": answer.strip(), "verdict": "abstained", "cites": [], "atoms": []}]
    for s in sentences(answer):
        cites = citations(s)
        body = CITE.sub("", s).strip()
        if not body or re.fullmatch(r"[\W_]*", body):
            continue
        bad_cites = [c for c in cites if c not in shown]
        evidence = " ".join(norm(by_id[c]) for c in cites if c in shown and c in by_id)
        checks = [{"kind": k, "text": a, "found": norm(a) in evidence} for k, a in atoms(s)]
        if not cites:
            verdict, reason = "removed", "no citation"
        elif bad_cites:
            verdict, reason = "removed", f"cites evidence it was not shown: {', '.join(bad_cites)}"
        elif any(not c["found"] for c in checks):
            missing = ", ".join(c["text"] for c in checks if not c["found"])
            verdict, reason = "removed", f"not in the cited evidence: {missing}"
        else:
            verdict, reason = "supported", ""
        report.append({"sentence": s, "cites": cites, "atoms": checks, "verdict": verdict, "reason": reason})
        if verdict == "supported":
            kept.append(s)
    return (" ".join(kept) if kept else ABSTAIN), report
