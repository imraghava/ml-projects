import copy

from evidence_analyst.audit import AuditLog
from evidence_analyst.case import load_evidence, load_questions, render
from evidence_analyst.llm import ScriptedModel
from evidence_analyst.metrics import score, summarise
from evidence_analyst.pipeline import Analyst
from evidence_analyst.retrieval import BM25, tokens
from evidence_analyst.verify import ABSTAIN, atoms, citations, norm, sentences, verify

ITEMS = load_evidence()
BY_ID = {it["id"]: render(it) for it in ITEMS}
Q = load_questions()


def test_case_is_intact_and_questions_point_at_real_evidence():
    assert len(ITEMS) == 77 and len(Q) == 65
    ids = {it["id"] for it in ITEMS}
    for q in Q:
        assert set(q["gold"]) <= ids
        if q["answerable"]:
            text = norm(" ".join(BY_ID[g] for g in q["gold"]))
            for f in q["facts"]:
                if f != "38 minutes":  # the one fact that needs arithmetic (23:03 to 23:41)
                    assert norm(f) in text, (q["id"], f)


def test_tokens_split_file_names_and_times():
    t = tokens("Copied kestrel_bom_2026.xlsx at 23:05")
    assert "kestrel_bom_2026.xlsx" in t and "bom" in t and "23:05" in t


def test_bm25_finds_the_usb_event():
    hits = BM25(ITEMS).search("serial number of the USB drive", 3)
    assert any("4C530001230521" in it["text"] for it, _ in hits)


def test_sentences_keep_decimals_and_file_names():
    s = sentences("It is 1.42 GB [E007]. The file kestrel_bom_2026.xlsx was read [E009].")
    assert len(s) == 2


def test_atoms_and_citations():
    s = "Dana Okafor uploaded kestrel_bom_2026.xlsx (4.3 MB) to upload.filedrop-share.net at 23:34 [E012, E017]."
    kinds = {k for k, _ in atoms(s)}
    assert {"time", "file", "domain", "size", "name"} <= kinds
    assert citations(s) == ["E012", "E017"]


def test_verifier_keeps_supported_and_removes_invented_or_uncited():
    shown = {"E006", "E010"}
    ans = ("A SanDisk Ultra Fit with serial 4C530001230521 was connected at 23:03 [E006]. "
           "It was removed at 23:59 [E006]. Files went to E:\\backup [E010]. It was a Kingston drive.")
    final, report = verify(ans, shown, BY_ID)
    verdicts = [r["verdict"] for r in report]
    assert verdicts == ["supported", "removed", "supported", "removed"]
    assert "23:59" not in final and "23:03" in final
    assert "not in the cited evidence: 23:59" in report[1]["reason"]


def test_verifier_checks_single_names():
    final, report = verify("A SanDisk drive was connected [E006]. It was a Kingston drive [E006].", {"E006"}, BY_ID)
    assert [r["verdict"] for r in report] == ["supported", "removed"]


def test_verifier_rejects_citations_to_evidence_not_shown():
    final, report = verify("The upload was at 23:34 [E012].", {"E006"}, BY_ID)
    assert final == ABSTAIN and "not shown" in report[0]["reason"]


def test_audit_chain_detects_tampering():
    log = AuditLog()
    for i in range(3):
        log.add(f"q{i}", "answer", ITEMS[:2], "m", {"k": 5}, [], when="2026-01-01T00:00:00Z")
    assert log.verify() == (True, None)
    bad = copy.deepcopy(log)
    bad.records[1]["answer"] = "changed"
    assert bad.verify() == (False, 2)


def test_pipeline_and_metrics_end_to_end():
    m = ScriptedModel([("serial", "The serial is 4C530001230521 [E006]. It was bought in 2024 [E006].")])
    a = Analyst(ITEMS, m, k=5)
    q = next(x for x in Q if "serial number of the USB drive used on WS-ENG-114" in x["question"])
    naive = a.naive_rag(q["question"])
    ver = a.verified_rag(q["question"], naive)
    corpus = norm(" ".join(BY_ID.values()))
    s_naive, s_ver = score(q, naive, corpus, BY_ID), score(q, ver, corpus, BY_ID)
    assert s_naive["correct"] and s_ver["correct"]
    assert s_naive["unsupported_sentences"] == 1 and s_ver["unsupported_sentences"] == 0
    summary = summarise([s_ver])
    assert summary["accuracy"] == 100.0 and summary["unsupported_sentence_rate"] == 0.0


def test_unanswerable_is_correct_only_when_abstaining():
    q = next(x for x in Q if not x["answerable"])
    corpus = norm(" ".join(BY_ID.values()))
    assert score(q, {"answer": ABSTAIN}, corpus, BY_ID)["correct"]
    assert not score(q, {"answer": "It was hunter2 [E005]."}, corpus, BY_ID)["correct"]
