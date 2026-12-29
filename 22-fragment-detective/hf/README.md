---
title: Fragment Detective
emoji: 🔎
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
license: mit
short_description: Digital forensics with ML.NET - what file was this block?
tags:
  - digital-forensics
  - file-carving
  - ml-net
  - csharp
  - aspnet-core
  - classification
---

# 🔎 Fragment Detective

When files are deleted, blocks of them stay on the disk with nothing to say what they were. Forensic examiners
recover them by file carving. This app identifies the file type of each 512-byte block (14 types: JPEG, PNG, GIF,
BMP, PDF, ZIP, Gzip, WAV, Linux executables, text, HTML, JSON, CSV, XML) with an ML.NET model trained in C#, even
from the middle of a file where there is no header. Try the built-in evidence image, or scan your own file (read in
memory, never stored).

Source code, data, tests and results: [github.com/imraghava/ml-projects/tree/main/22-fragment-detective](https://github.com/imraghava/ml-projects/tree/main/22-fragment-detective)
