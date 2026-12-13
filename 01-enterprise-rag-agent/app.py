"""Gradio web app (also the Hugging Face Space entry point)."""

from __future__ import annotations

import html
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import gradio as gr  # noqa: E402

from ragagent.service import get_agent  # noqa: E402

EXAMPLES = [
    "How do I return a 404 error when an item doesn't exist?",
    "How do I load an ML model once at startup and release it on shutdown?",
    "My React app runs on another domain. How do I let it call the API?",
    "How do I protect an endpoint with OAuth2 scopes?",
    "How do I configure Django ORM migrations?",
]

CSS = """
.src-card {border:1px solid #e5e7eb;border-radius:10px;padding:10px 12px;margin-bottom:8px;background:#fafafa}
.src-card a {font-weight:600;text-decoration:none}
.src-num {display:inline-block;min-width:22px;color:#2563eb;font-weight:700}
.src-meta {color:#6b7280;font-size:12px;margin-top:2px}
.badge {display:inline-block;padding:2px 10px;border-radius:999px;background:#eef2ff;color:#3730a3;font-size:13px}
"""


def sources_html(ans) -> str:
    if ans.refused:
        return "<p>No sources: the question is outside the documentation, so the agent declined to answer.</p>"
    cards = []
    for s in ans.cited_sources:
        cards.append(
            f"<div class='src-card'><span class='src-num'>[{s.number}]</span>"
            f"<a href='{html.escape(s.chunk.url)}' target='_blank'>{html.escape(s.chunk.header)}</a>"
            f"<div class='src-meta'>{html.escape(s.chunk.url.split('//')[1])}</div></div>"
        )
    return "".join(cards) or "<p>No citations.</p>"


def respond(message: str, history: list[dict]):
    message = (message or "").strip()
    if not message:
        return history, gr.update(), gr.update(), ""
    ans = get_agent().answer(message)
    status = "🛑 Refused (out of scope)" if ans.refused else ("✅ Grounded" if ans.grounded else "⚠️ Ungrounded")
    reply = f"{ans.text}\n\n<sub>{status} · {ans.engine} · {ans.latency_ms:.0f} ms</sub>"
    history = history + [{"role": "user", "content": message}, {"role": "assistant", "content": reply}]
    trace = "\n".join(f"{i + 1}. `{step}`" for i, step in enumerate(ans.trace))
    return history, sources_html(ans), trace, ""


def build() -> gr.Blocks:
    agent = get_agent()
    with gr.Blocks(title="Enterprise RAG Agent") as demo:
        gr.Markdown(
            "# 📚 Enterprise RAG Agent\n"
            "Ask questions about the engineering documentation (FastAPI docs, 123 pages). "
            "Every answer **cites its sources** or **declines** when the docs don't cover the question.\n\n"
            f"<span class='badge'>Retrieval: BM25 + {agent.retriever.embedder.name} · RRF</span> "
            f"<span class='badge'>Answering: {agent.engine}</span>"
        )
        with gr.Row():
            with gr.Column(scale=3):
                chat = gr.Chatbot(height=520, label="Conversation", buttons=["copy"])
                box = gr.Textbox(placeholder="Ask about the docs…", show_label=False, submit_btn=True)
                gr.Examples(EXAMPLES, inputs=box)
            with gr.Column(scale=2):
                gr.Markdown("### Sources")
                srcs = gr.HTML("<p>Citations appear here.</p>")
                with gr.Accordion("Agent trace", open=False):
                    trace = gr.Markdown()
        box.submit(respond, [box, chat], [chat, srcs, trace, box])
        gr.Markdown(
            "<sub>Corpus: FastAPI documentation (MIT). Source code: "
            "[github.com/imraghava/ml-projects](https://github.com/imraghava/ml-projects)</sub>"
        )
    return demo


if __name__ == "__main__":
    theme = gr.themes.Soft(font=["Inter", "ui-sans-serif", "system-ui", "sans-serif"])
    build().launch(css=CSS, theme=theme)
