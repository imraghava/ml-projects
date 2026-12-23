---
title: Interview Answer Coach
emoji: 🎤
colorFrom: indigo
colorTo: green
sdk: static
pinned: false
license: mit
short_description: STAR score and tips for interview answers, C# in browser
tags:
  - interview
  - text-classification
  - blazor
  - csharp
---

# 🎤 Interview Answer Coach

Paste a behavioural interview answer ("Tell me about a time...") and see every sentence labelled as
**Situation, Task, Action or Result**, a STAR score out of 100 and tips to make it stronger.
The model is a softmax regression with Viterbi decoding, written and trained from scratch in C#,
running in your browser with Blazor WebAssembly. Nothing you type leaves your device.
Install it on your phone: open this page and choose **Add to Home Screen**.

The model was trained on synthetic answers and tested on 30 hand-written ones, so treat it as a practice coach.

Source code and results: [github.com/imraghava/ml-projects/tree/main/16-interview-coach](https://github.com/imraghava/ml-projects/tree/main/16-interview-coach)
