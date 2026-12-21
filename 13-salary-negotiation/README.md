# 13 · Salary Negotiation Simulator (Python + Bayesian AI, in the browser)

**Practise asking for a raise or a better job offer against an AI boss with a hidden walk-away number. A Bayesian coach reads the boss from every offer and every word, and tells you how much to ask for. The Python runs in your browser through Pyodide, and you can install it on your phone.**

![Salary Negotiation Simulator demo](demo/demo.gif)

**🤗 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/salary-negotiation)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/salary-negotiation-v1)

## The idea in plain English

When you ask for more money, you face two risks. Ask too little and you leave money on the table. Ask too much and the other side may walk away. What makes it hard is that you don't know their limit. Game theorists call this **bargaining with incomplete information**. It's #16 on the *"Game Theory: human behaviour, decoded"* list.

But the other side leaks clues: how low they open, how big each step is, and what they say ("that's above our budget" vs "let me see what I can do"). **Bayes' rule** turns those clues into a probability for every possible limit. This project gives you an AI boss to practise on, and a coach that does the Bayesian reading for you.

| Tab | What you do | What's behind it |
|---|---|---|
| 🤝 **Negotiate** | Pick a scenario (3 job offers, 1 raise). Ask, hold, or accept. Drag the slider to see the chance they can pay and the risk they walk. At the end, the hidden limit is revealed. | **Bayesian inference** over 2,415 possible bosses; expected-value advice |
| 🧪 **Strategy lab** | Five negotiating styles face the same 80 bosses, live in your browser. | Monte Carlo simulation in Python |
| ❓ **How it works** | The boss's rules and the coach's maths, in plain words. | |

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/salary-negotiation](https://huggingface.co/spaces/imraghava/salary-negotiation).

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). It works offline after the first visit. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/salary-negotiation-v1).

**On your computer** (Python 3.10+; Node.js 20+ only for the web build):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/13-salary-negotiation
pip install -e ".[dev]"
negotiate play --coach      # negotiate in the terminal, with the coach's advice
pytest -q                   # 172 tests
negotiate experiments       # re-creates reports/RESULTS.md

npm install && python scripts/build_site.py   # builds the web app into dist/
python -m http.server -d dist 8000             # open http://localhost:8000
```

## What the simulations show

All numbers come from `negotiate experiments` and repeat exactly ([`reports/RESULTS.md`](reports/RESULTS.md)). Every strategy faces the **same** 1,000 bosses (250 in each scenario), with the same hidden limits. "Share of the limit" is what you end up with divided by the most the boss could pay; if the boss walks away, you get your fallback (your current pay).

| Strategy | Share of the boss's limit | Gain over the first offer | Boss walked away |
|---|---|---|---|
| 🧠 **Follow the Bayesian coach** | **98.0%** | **+$10,296** | 1.9% |
| Ask for 10% more (the usual tip) | 92.3% | +$4,836 | 25.3% |
| Accept the first offer | 88.1% | $0 | 0% |
| Split the difference | 85.0% | −$3,166 | 50.3% |
| Anchor 25% high and hold | 74.7% | −$14,419 | 97.9% |

**1. Taking the first offer leaves about 12% on the table.** Every boss opens below its limit.

**2. "Ask for 10% more" helps, but it's a blind rule.** For new jobs it works well (about 4% of bosses walked away). For the raise, where the first offer is already close to the limit, 10% more is over it, and 88% of those bosses walked away.

**3. Anchoring high backfires when the other side can walk.** Asking 25% over the first offer and refusing to move lost money on average.

**4. Reading the boss wins.** The coach got 98% of the limit, more than twice the gain of the 10% rule, with a walk-away rate of only 1.9%. It lands within 3% of the limit in 82% of negotiations.

**5. How well does the coach read the boss?** From the first offer alone, its estimate of the hidden limit is off by **2.1%** on average, against 4.2% for the rule of thumb "their budget is 10% above the first offer". After two counter-offers it is off by 1.2%. Its "80% sure" range holds the true limit 80–89% of the time for the first four moves. **Limitation:** in the rare long negotiations (53 games reached a fourth counter-offer), the range held the limit only 59% of the time, so it is too confident late in the talks.

**Be fair about what this shows.** The coach knows how this AI boss behaves (its rules, not its numbers), and the simple rules don't. Real people don't follow a formula, and the salary ranges are made-up practice numbers, not market data. What carries over to real life is the method: treat every offer and every sentence as evidence, and weigh the money you could gain against the risk of losing the deal.

## How it works

```
src/negotiate/
├── scenarios.py    4 practice scenarios (made-up salary ranges)
├── employer.py     the AI boss: hidden limit, opening offer, concession curve, walk-away risk
├── coach.py        Bayesian estimate of the limit + the ask with the best expected outcome
├── strategies.py   5 simulated negotiators
├── experiments.py  the experiments behind this README
├── api.py          a JSON API that the web app calls through Pyodide
└── cli.py          `negotiate play` and `negotiate experiments`
web/                index.html, app.js (drawing only), style.css, manifest + service worker (installable, offline)
scripts/            build_site.py (copies Python + Pyodide into dist/), pyodide_smoke.mjs, make_icons.py
tests/              172 pytest tests
```

**The boss.** Its limit is drawn at random from the scenario's range. It opens at 82–92% of the limit for a new job (92–97% for a raise), then concedes along a curve, `offer(t) = opening + (ceiling − opening) × (t/5)^(1/β)`: tough bosses (β = 0.4) barely move until the end, flexible ones (β = 2.5) move early. Asks within its limit are accepted as soon as its plan reaches them, and always in the last round. Asks over the limit get an honest "that's above our budget", plus a walk-away risk of 15% just over the limit, rising to 100% at 15% over.

**The coach.** It keeps a probability for every combination of 161 limits × 3 styles × 5 ceilings and applies Bayes' rule: the opening offer gives an exact likelihood band, each counter-offer is scored against the curve that combination predicts, and the boss's words count as near-certain evidence (with a 2% allowance for a misread). For every possible ask it then averages the outcome over all the bosses it still believes in (you get the ask if they can pay it; otherwise they may walk), and suggests the ask with the highest average.

**Python in the browser.** The web app is plain HTML and JavaScript that draws the screen; every decision is made by the same Python package the tests run, loaded into [Pyodide](https://pyodide.org) (CPython compiled to WebAssembly). The Pyodide files are served with the site, so it works offline as an installed app. CI also runs a game inside Pyodide under Node to prove the package works there.

## Tech

**Python 3 (standard library only) · Pyodide (WebAssembly) · Bayesian inference · expected-value decision making · Monte Carlo simulation · pytest · ruff · vanilla JavaScript + SVG · PWA (manifest + service worker) · Capacitor (Android APK) · GitHub Actions · Hugging Face Spaces · Playwright**

**In one sentence, for interviews:** I built a salary negotiation simulator in pure Python that runs in the browser through Pyodide: an AI boss with a hidden walk-away number, and a Bayesian coach that infers that number from offers and wording and recommends the ask with the best expected outcome, which captures 98% of the boss's limit in 1,000 simulated negotiations against 92% for the usual "ask for 10% more" advice.

---

*Inspired by "Game Theory: human behaviour, decoded", an infographic by @povofshalinii (#16, negotiation). Salary ranges are illustrative, not market data, and nothing here is career or financial advice.*
