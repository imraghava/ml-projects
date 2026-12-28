---
title: Connect Four vs AI
emoji: 🔴
colorFrom: blue
colorTo: yellow
sdk: static
pinned: false
license: mit
short_description: Minimax + alpha-beta + a learned evaluation, in Lua
tags:
  - lua
  - fengari
  - minimax
  - alpha-beta-pruning
  - game-ai
  - logistic-regression
---

# 🔴 Connect Four vs AI

Play Connect Four against an AI that looks ahead with minimax search and alpha-beta pruning, and judges the
positions it can't see past with a logistic-regression model it learned from 3,000 self-play games. Five difficulty
levels, a hint button, an AI-vs-AI mode (learned model vs a hand-written score) and a live race between plain
minimax and alpha-beta. All of it is Lua, running in your browser with Fengari; nothing you do leaves it. Install it
on your phone: **Add to Home Screen**.

Source code, tests and results: [github.com/imraghava/ml-projects/tree/main/21-connect-four](https://github.com/imraghava/ml-projects/tree/main/21-connect-four)
