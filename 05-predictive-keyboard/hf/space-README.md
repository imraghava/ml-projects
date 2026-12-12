---
title: Predictive Keyboard
emoji: ⌨️
colorFrom: indigo
colorTo: blue
sdk: static
pinned: false
license: mit
short_description: Kneser-Ney next-word prediction for technical writing
tags:
  - language-model
  - n-gram
  - kneser-ney
  - autocomplete
---

# ⌨️ Predictive Keyboard for Technical Writing

Type about APIs and get three next-word suggestions that update with every letter.
Press **Tab** or **1/2/3** to accept.

- An interpolated **Kneser-Ney trigram** model written from scratch, trained on 139K words of
  FastAPI, Pydantic and Typer documentation (MIT)
- **51.9% of keystrokes saved** on held-out documents; the right word is in the top 3 suggestions
  **30.2%** of the time before a single letter is typed
- Runs entirely in the browser: 0.8 MB of lookup tables, about 2 µs per suggestion, with
  suggestions identical to the Python model (verified by a parity test)

Code, evaluation and tests: https://github.com/imraghava/ml-projects/tree/main/05-predictive-keyboard
