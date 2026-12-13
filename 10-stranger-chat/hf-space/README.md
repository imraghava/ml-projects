---
title: Stranger Chat
emoji: 💬
colorFrom: indigo
colorTo: purple
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
pinned: false
license: mit
short_description: Chat with a stranger; ML.NET blocks abuse and scams
models:
  - imraghava/stranger-chat-safety-model
tags:
  - ml-net
  - csharp
  - content-moderation
  - text-classification
---

# 💬 Stranger Chat

Talk to a random person from anywhere in the world. Before any message reaches the other person,
an **ML.NET** model checks it and blocks insults, harassment and scams. Links, emails and phone
numbers are hidden automatically. No sign-up, and nothing is saved.

**Try it:** open this Space in two browser windows (or send the link to a friend), tick the 18+
box and press **Start chatting** in both.

## How this Space works

The main app is C# (ASP.NET Core + SignalR). This Space is its Python edition, because free
Hugging Face Spaces run Python:

- `app.py` is the Gradio page, and `chat_core.py` pairs strangers and delivers or blocks messages.
- `scorer/` is a small self-contained .NET program that loads **the same trained ML.NET model** and
  the same C# safety rules. Python sends it each message and gets back a verdict in under a millisecond.
- A parity test in CI checks that this Space's verdicts match the C# app's on 1,095 messages, exactly.

## Results

On 10,418 held-out messages the model gives the right label 93.2% of the time and blocks 1.9% of
friendly messages by mistake. On hand-written chat messages it blocks 22 of 25 abusive ones and
none of 50 friendly ones, but only 10 of 20 modern scams.

Source code, the C# app, training data, full results and a demo video:
[github.com/imraghava/ml-projects/tree/main/10-stranger-chat](https://github.com/imraghava/ml-projects/tree/main/10-stranger-chat)
