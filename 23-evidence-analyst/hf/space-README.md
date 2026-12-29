---
title: Evidence Analyst
emoji: 🔍
colorFrom: green
colorTo: indigo
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
pinned: false
license: mit
short_description: LLM forensic Q&A that cites evidence, verifier + audit log
models:
  - Qwen/Qwen2.5-1.5B-Instruct
tags:
  - digital-forensics
  - rag
  - hallucination
  - explainable-ai
  - audit
---

# 🔍 Evidence Analyst

Ask questions about a fictional forensic case (theft of design files at an invented company). An open LLM
(Qwen2.5-1.5B-Instruct) answers only from the evidence and cites it for every sentence; a verifier checks every
time, file name, ID, address, hash and name against the evidence it cites and removes what isn't there; every answer
is written to a hash-chained audit log you can verify. Research prototype for "A Trustworthy and Explainable LLM
Framework for Automated Digital Forensic Evidence Analysis". All people, companies and data are invented.

Code, evaluation and technical report: [github.com/imraghava/ml-projects/tree/main/23-evidence-analyst](https://github.com/imraghava/ml-projects/tree/main/23-evidence-analyst)
