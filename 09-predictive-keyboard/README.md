# Predictive Keyboard for Technical Writing

**A from-scratch interpolated Kneser-Ney language model that suggests the next word as you type, trained on developer documentation. It saves 51.9% of keystrokes on documents it has never seen, and runs live in the browser.**

![Python](https://img.shields.io/badge/python-3.10%2B-blue) ![NLP](https://img.shields.io/badge/NLP-Kneser--Ney%20n--grams-purple) ![JavaScript](https://img.shields.io/badge/browser-JavaScript-f7df1e) ![tests](https://img.shields.io/badge/tests-8%20passing-brightgreen) [![Hugging Face](https://img.shields.io/badge/%F0%9F%A4%97%20Try%20it-Hugging%20Face-yellow)](https://huggingface.co/spaces/imraghava/predictive-keyboard)

## 🎬 Demo

[![Demo video](demo/demo.gif)](demo/demo.mp4)

▶️ **[Watch the video (MP4)](demo/demo.mp4)** · 🤗 **[Type with it on Hugging Face](https://huggingface.co/spaces/imraghava/predictive-keyboard)**

## ▶️ Try it yourself

**In the browser:** open the [live keyboard](https://huggingface.co/spaces/imraghava/predictive-keyboard) and start typing about APIs, e.g. "you can declare the…". Press **Tab** or **1/2/3** to accept a suggestion and watch the "Saved" counter.

**Locally (1 minute):**

```bash
git clone https://github.com/imraghava/ml-projects.git && cd ml-projects/09-predictive-keyboard
pip install -e ".[dev]"
keyboard run                          # perplexity + keystroke-savings evaluation into reports/
keyboard suggest "you can "           # ['use', 'also', 'declare']
keyboard suggest "the path op"        # ['operation', 'operations', 'openapi']
keyboard export-web                   # builds web/model.json
python -m http.server -d web 8000     # open http://localhost:8000
pytest -q                             # 8 tests, including Python ↔ JavaScript parity
```

---

## In one minute (for non-technical readers)

Phone keyboards guess your next word. This project builds that from first principles for a specialist domain, technical writing about APIs, where generic keyboards are poor at guessing words like "parameter", "decorator" or "pydantic".

- It learned from **139,000 words** of public documentation for three popular Python libraries.
- On **52 documents it never saw**, it saves **51.9% of keystrokes**. In the demo, a 15-word sentence took **21 key presses instead of 87**.
- Everything runs in your browser: no server, no API, under 1 MB, about 2 microseconds per suggestion.

![Keyboard](docs/web-keyboard.png)

## How it works

1. **Corpus:** FastAPI, Pydantic and Typer docs (MIT), with code blocks and markup stripped and text split into 11,030 sentences. Train and test are split **by document**, so no test page leaks into training.
2. **Model:** interpolated **Kneser-Ney**, implemented from scratch (`ngram.py`), with discount 0.75 and lower orders using *continuation counts*. A word that's common but only ever appears after one other word, like "francisco" after "san", doesn't get suggested everywhere. Probabilities sum to 1 for every context, and there's a test for it.
3. **Suggestion tables:** for each seen two-word context, the top 8 words are precomputed and ranked by the full model probability. At typing time the engine backs off: two-word context → previous word → common words → completion of the letters typed so far.
4. **Browser engine:** `web/engine.js` reimplements the lookup. A test runs it under Node on **more than 5,000 (context, prefix) cases** from held-out text and requires identical suggestions to Python. It matches 100%.

## Results (held-out documents: 1,897 sentences, 30,548 words)

| Model order | Perplexity ↓ |
|---|---:|
| Unigram | 422.3 |
| Bigram KN | 147.5 |
| **Trigram KN** (used) | **121.3** |
| 4-gram KN | 115.9 |

| Suggestion source | Keystrokes saved ↑ | Right word in top 3 (no letters typed) | Top 1 |
|---|---:|---:|---:|
| Most frequent words + completion | 45.1% | 11.4% | 2.3% |
| Bigram (previous word) | 49.4% | 24.7% | 14.0% |
| **Trigram Kneser-Ney (two words)** | **51.9%** | **30.2%** | **18.4%** |

![Results](reports/figures/results.png)

**Reading this honestly:** most raw savings come from *word completion*, which any keyboard does. The language model's real contribution is **predicting the word before you type it**: top-3 accuracy nearly triples, from 11% to 30%, which is the moment a keyboard feels smart. The 4-gram lowers perplexity a little further, but its tables are much larger for little gain, so the trigram ships.

Example suggestions with no letters typed: "you can" → use / also / declare; "path operation" → function / decorator / functions; "declare the" → type / parameter / return.

## Project structure

```
09-predictive-keyboard/
├── src/keyboard/
│   ├── corpus.py      # Markdown → sentences, document-level train/test split
│   ├── ngram.py       # interpolated Kneser-Ney, any order, perplexity
│   ├── suggest.py     # pruned top-k tables, backoff suggestion, typing simulation
│   ├── evaluate.py    # perplexity by order, keystroke savings by suggestion source
│   ├── export_web.py  # compact tables for the browser (0.8 MB)
│   └── cli.py         # keyboard build-corpus | run | export-web | suggest
├── web/               # engine.js (JS port), app.js, index.html: the Hugging Face Space
├── data/              # sentences.jsonl + source licences
└── tests/             # 8 tests: KN math, cleaning, suggestions, typing simulation, JS parity
```

**Tech:** Python (from-scratch Kneser-Ney, no NLP libraries), JavaScript ES modules, Node.js parity test, Playwright UI check, Hugging Face static Space deployed by GitHub Actions, pytest, matplotlib.
