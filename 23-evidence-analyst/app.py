"""Evidence Analyst: ask questions about a (fictional) forensic case. An open LLM answers ONLY from the evidence and
cites it; a verifier checks every sentence against what it cites and removes what isn't backed; every answer is
written to a hash-chained audit log. Runs as a Hugging Face Space (Gradio)."""
import html
import json
import os
import re
from pathlib import Path

import gradio as gr

from evidence_analyst.audit import AuditLog
from evidence_analyst.case import load_evidence, load_questions, render
from evidence_analyst.pipeline import Analyst

ROOT = Path(__file__).resolve().parent
ITEMS = load_evidence()
BY = {it["id"]: it for it in ITEMS}
RESULTS = json.loads((ROOT / "reports" / "results.json").read_text()) if (ROOT / "reports" / "results.json").exists() else None
K = RESULTS["chosen"]["k"] if RESULTS else 5
TH = RESULTS["chosen"]["threshold"] if RESULTS else 0.0
EXAMPLES = [q["question"] for q in load_questions() if q["split"] == "dev"][:8] + [
    "Which file was both copied to USB and uploaded online?", "What password did Dana Okafor use to log on to WS-ENG-114?"]

try:
    import spaces  # ZeroGPU on Hugging Face; absent elsewhere
except ImportError:
    spaces = None

if os.environ.get("EVIDENCE_FAKE"):
    from evidence_analyst.llm import ScriptedModel
    MODEL = ScriptedModel([("usb", "A SanDisk Ultra Fit was connected at 23:03 [E006]. It was a Kingston drive [E006].")])
else:
    from evidence_analyst.llm import HFModel
    MODEL = HFModel()
    if spaces is not None:
        MODEL.to("cuda")


def _generate(system, user):
    return MODEL(system, user)


generate = spaces.GPU(duration=60)(_generate) if spaces is not None else _generate
ANALYST = Analyst(ITEMS, generate, k=K, threshold=TH)
ANALYST.model = generate
AUDIT = AuditLog()

CSS = """
.ev{border:1px solid #2a3550;border-radius:10px;padding:8px 10px;margin:6px 0;background:#121a2b;font-size:14px}
.ev b{color:#7fd1b9} .ev small{color:#8a96ad}
.cite{background:#1f6f5c;color:#fff;border-radius:5px;padding:0 4px;font-weight:600}
.ok{color:#37c59a;font-weight:700} .no{color:#ef6a5b;font-weight:700}
.ans{font-size:18px;line-height:1.5;padding:10px 14px;border-radius:12px;background:#10251f;border:1px solid #1f6f5c}
.ans.abst{background:#2a1d14;border-color:#8a5a2b}
.raw{font-size:14px;color:#b9c2d3;padding:8px 12px;border-left:3px solid #4a5a80;background:#121a2b}
table.v{width:100%;border-collapse:collapse;font-size:13px} table.v td,table.v th{border-bottom:1px solid #2a3550;padding:5px;text-align:left;vertical-align:top}
"""


def cite_html(text):
    return re.sub(r"\[(E\d{3}(?:\s*[,;]\s*E\d{3})*)\]", lambda m: f"<span class='cite'>[{m.group(1)}]</span>", html.escape(text))


def evidence_html(ids):
    return "".join(f"<div class='ev'><b>{i}</b> <small>{html.escape(BY[i]['time'])} · {html.escape(BY[i]['source'])} · sha256 {BY[i]['sha256'][:12]}…</small><br>{html.escape(BY[i]['text'])}</div>" for i in ids)


def report_html(report):
    if not report:
        return ""
    rows = []
    for r in report:
        if r["verdict"] == "abstained":
            rows.append(f"<tr><td colspan='4'>Abstained: {html.escape(r.get('reason') or 'the model found no answer in the evidence')}</td></tr>")
            continue
        checks = ", ".join(f"<span class='{'ok' if c['found'] else 'no'}'>{'✓' if c['found'] else '✗'}</span> {html.escape(c['text'])}" for c in r["atoms"]) or "none"
        v = "<span class='ok'>kept</span>" if r["verdict"] == "supported" else f"<span class='no'>removed</span><br><small>{html.escape(r['reason'])}</small>"
        rows.append(f"<tr><td>{cite_html(r['sentence'])}</td><td>{', '.join(r['cites']) or '-'}</td><td>{checks}</td><td>{v}</td></tr>")
    return "<table class='v'><tr><th>Sentence the model wrote</th><th>Cites</th><th>Details checked in the cited evidence</th><th>Verdict</th></tr>" + "".join(rows) + "</table>"


def audit_rows():
    return [[r["n"], r["question"][:60], r["answer"][:70], r["removed_sentences"], r["prev"][:12] + "…", r["hash"][:12] + "…"] for r in AUDIT.records]


def ask(question):
    question = (question or "").strip()
    if not question:
        return "", "", "", "", audit_rows()
    naive = ANALYST.naive_rag(question)
    ver = ANALYST.verified_rag(question, naive)
    AUDIT.add(question, ver["answer"], [BY[i] for i in naive.get("shown", [])], MODEL.name, {"k": K, "threshold": TH, "decoding": "greedy"}, ver["report"])
    abst = "Not supported by the evidence" in ver["answer"]
    ans = f"<div class='ans{' abst' if abst else ''}'>{cite_html(ver['answer'])}</div>"
    raw = f"<div class='raw'><b>What the model wrote before checking:</b><br>{cite_html(naive.get('raw', ''))}</div>"
    return ans, raw, report_html(ver["report"]), evidence_html(naive.get("shown", [])), audit_rows()


def check_chain():
    ok, bad = AUDIT.verify()
    if not AUDIT.records:
        return "The log is empty: ask a question first."
    return f"✅ All {len(AUDIT.records)} records verified: every hash matches and each links to the one before." if ok else f"❌ The chain breaks at record {bad}."


with gr.Blocks(title="Evidence Analyst: trustworthy LLM answers for digital forensics") as demo:
    gr.Markdown("# 🔍 Evidence Analyst\nAsk about **case HD-2026-0417**, the (fictional) theft of the *Kestrel* drone design files at Halvorsen Dynamics. "
                f"An open LLM ({MODEL.name.split('/')[-1]}) answers **only from the evidence** and cites it; a **verifier** checks every sentence against the evidence it cites "
                "and removes anything that isn't there; every answer goes into a **hash-chained audit log**. All people, companies and data are invented.")
    with gr.Tab("Ask"):
        with gr.Row():
            q = gr.Textbox(label="Question", placeholder="e.g. Which files were copied to the USB drive?", scale=5, elem_id="question")
            btn = gr.Button("Ask", variant="primary", scale=1, elem_id="ask")
        gr.Examples(EXAMPLES, inputs=q)
        ans = gr.HTML(elem_id="answer")
        with gr.Accordion("How the verifier checked it", open=True):
            rep = gr.HTML(elem_id="report")
            raw = gr.HTML(elem_id="raw")
        with gr.Accordion("Evidence shown to the model", open=False):
            ev = gr.HTML(elem_id="evidence")
    with gr.Tab("Audit log"):
        gr.Markdown("Each record stores the question, the answer, the IDs and SHA-256 hashes of the evidence used, the model and its settings, and the hash of the record before it.")
        log = gr.Dataframe(headers=["#", "Question", "Answer", "Removed sentences", "Previous hash", "Hash"], value=[], elem_id="audit", wrap=True)
        chk = gr.Button("Verify the chain", elem_id="verify")
        chk_out = gr.Markdown(elem_id="chain")
    with gr.Tab("Case file"):
        gr.Dataframe(value=[[it["id"], it["time"], it["type"], it["source"], it["text"]] for it in ITEMS], headers=["ID", "Time", "Type", "Source", "Text"], wrap=True)
    with gr.Tab("Results"):
        gr.Markdown((ROOT / "reports" / "RESULTS.md").read_text() if (ROOT / "reports" / "RESULTS.md").exists() else "Results appear after the evaluation runs.")
        gr.Markdown("Code, data, evaluation and the technical report: [github.com/imraghava/ml-projects/tree/main/23-evidence-analyst](https://github.com/imraghava/ml-projects/tree/main/23-evidence-analyst) · Tableau: [public.tableau.com/app/profile/raghava](https://public.tableau.com/app/profile/raghava)")
    btn.click(ask, q, [ans, raw, rep, ev, log])
    q.submit(ask, q, [ans, raw, rep, ev, log])
    chk.click(check_chain, None, chk_out)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 7860)), css=CSS)
