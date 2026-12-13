"""Stranger Chat on Hugging Face: the Python edition of project 10.

Two random people chat in the browser. Every message is checked by the same ML.NET model as the
C# app (through the scorer bridge) and blocked if it looks abusive or like a scam. Contact details
are hidden. Nothing is stored.
"""

from __future__ import annotations

import os
import re

import gradio as gr

from chat_core import MAX_LENGTH, ChatServer
from scorer_client import Scorer

try:  # ZeroGPU Spaces must declare a GPU function. This app needs no GPU: the model runs on CPU in < 1 ms.
    import spaces

    @spaces.GPU(duration=5)
    def _gpu_not_needed() -> bool:
        return True
except ImportError:
    pass

scorer = Scorer()
server = ChatServer(scorer.check)
_last_render: dict[str, int] = {}

REPO = "https://github.com/imraghava/ml-projects/tree/main/10-stranger-chat"
INTRO = f"""
# 💬 Stranger Chat
**Talk to a random person from anywhere in the world. No sign-up. Nothing is saved.**

- 🛡️ An **ML.NET** model checks every message and blocks abuse and scams before they reach you
- 🔒 Links, emails and phone numbers are hidden automatically
- ⏭️ Not enjoying it? Tap **Next stranger**, or **Report**

*Tip: open this page in two browser windows to chat with yourself.*
[Source code and results on GitHub]({REPO})
"""


def _esc(text: str) -> str:
    """Show the user's text literally, never as Markdown or HTML."""
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|~<>])", r"\\\1", text)


def _status(state: str, events) -> str:
    if state == "waiting":
        return "⏳ **Looking for someone to chat with…**"
    if state == "chatting":
        return "🟢 **You're chatting with a random stranger.** Say hi!"
    if state == "ended":
        notes = [e.text for e in events if e.kind == "note"]
        return f"⚪ **{notes[-1] if notes else 'Chat ended.'}** Tap *New chat* to meet someone."
    return ""


def _messages(uid: str, events) -> list[dict]:
    out: list[dict] = []
    for e in events:
        if e.kind == "message":
            out.append({"role": "user" if e.sender == uid else "assistant", "content": _esc(e.text)})
        elif e.kind == "blocked":
            body = f"~~{_esc(e.text)}~~\n\n🚫 **Not sent:** {e.reason}"
            if e.risk > 0:
                body += f"\n\n*Safety model: {e.risk:.0%} likely harmful. Only you can see this.*"
            out.append({"role": "user", "content": body})
        elif e.kind == "note" and e.only_for == uid and out and out[-1]["role"] == "user":
            out[-1]["content"] += "\n\n🔒 *Links, emails and phone numbers are hidden to keep you safe.*"
    return out


def refresh(request: gr.Request):
    uid = request.session_hash
    state, events = server.view(uid)
    msgs = _messages(uid, events)
    key = hash((state, repr(msgs)))
    changed = _last_render.get(uid) != key
    _last_render[uid] = key
    chatting = state == "chatting"
    return (
        msgs if changed else gr.skip(),
        _status(state, events),
        f"🟢 {server.online()} online",
        gr.update(interactive=chatting),
        gr.update(interactive=chatting),
        gr.update(interactive=chatting),
        gr.update(value="Next stranger" if state in ("chatting", "waiting") else "New chat"),
    )


def start(adult: bool, request: gr.Request):
    if not adult:
        raise gr.Error("Please confirm you're 18 or older.")
    server.find_stranger(request.session_hash)
    return gr.update(visible=False), gr.update(visible=True)


def send(text: str, request: gr.Request):
    server.send(request.session_hash, text)
    return ""


def next_stranger(request: gr.Request):
    server.find_stranger(request.session_hash)


def report(request: gr.Request):
    server.report(request.session_hash)


with gr.Blocks(title="Stranger Chat") as demo:
    with gr.Column(visible=True) as welcome:
        gr.Markdown(INTRO)
        adult = gr.Checkbox(label="I'm 18 or older and I'll keep it friendly")
        start_btn = gr.Button("Start chatting", variant="primary")
    with gr.Column(visible=False) as chat:
        with gr.Row():
            status = gr.Markdown()
            online = gr.Markdown()
        chatbot = gr.Chatbot(height=460, show_label=False, buttons=[], group_consecutive_messages=False,
                             allow_tags=False, placeholder="Messages appear here.")
        with gr.Row():
            box = gr.Textbox(placeholder="Type a message…", show_label=False, max_length=MAX_LENGTH, scale=5,
                             interactive=False)
            send_btn = gr.Button("Send", variant="primary", scale=1, interactive=False)
        with gr.Row():
            next_btn = gr.Button("Next stranger")
            report_btn = gr.Button("Report", variant="stop", interactive=False)

    outputs = [chatbot, status, online, box, send_btn, report_btn, next_btn]
    timer = gr.Timer(1.0)
    timer.tick(refresh, outputs=outputs, show_progress="hidden")
    demo.load(refresh, outputs=outputs)

    start_btn.click(start, inputs=adult, outputs=[welcome, chat]).then(refresh, outputs=outputs)
    for trigger in (box.submit, send_btn.click):
        trigger(send, inputs=box, outputs=box, show_progress="hidden").then(refresh, outputs=outputs)
    next_btn.click(next_stranger).then(refresh, outputs=outputs)
    report_btn.click(report).then(refresh, outputs=outputs)

if __name__ == "__main__":
    demo.launch(server_name=os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1"))
