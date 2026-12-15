# 12 · Trust Arena: game theory you can play (TypeScript + AI)

**Would you trust a stranger you'll meet again? Play the world's most famous game-theory game against 8 classic strategies, re-run Robert Axelrod's 1980 tournament, watch trust evolve over 200 generations, and see an AI teach itself when trust pays. Everything runs in your browser.**

![Trust Arena demo](demo/demo.gif)

**🤗 [Play it live on Hugging Face](https://huggingface.co/spaces/imraghava/trust-arena)** · [Watch the demo video (1:51)](demo/demo.mp4)

## The idea in plain English

In a one-off deal, betraying the other person always pays more, whatever they do. That's the famous *prisoner's dilemma*. But when you'll meet the same person again, what you do today decides how you're treated tomorrow, and trust becomes the smart, even selfish, move. Game theorists call this a **repeated game**. It's #20, the most strategic behaviour, on the *"Game Theory: human behaviour, decoded"* list.

Trust Arena turns that idea into something you can play:

| Tab | What you do | What's behind it |
|---|---|---|
| 🎮 **Play** | 10 rounds of *trust* or *betray* against a mystery opponent. Then the opponent is revealed, and the AI tells you which strategy you play like. | **Bayesian inference** over your moves |
| 🏆 **Tournament** | Re-run Axelrod's round robin with 8 classic strategies plus our AI, and add mistakes with a slider. | 200-round matches, seeded random numbers |
| 🧬 **Evolution** | Start with equal numbers of each strategy and watch who survives 200 generations. | **Replicator dynamics** |
| 🤖 **AI learns** | Pick an opponent and watch an AI that starts knowing nothing learn how to play it. | **Q-learning** (reinforcement learning) |

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/trust-arena](https://huggingface.co/spaces/imraghava/trust-arena).

**On your computer** (needs [Node.js](https://nodejs.org) 20 or newer):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/12-trust-arena
npm install
npm run dev            # open the link it prints, usually http://localhost:5173
npm test               # 18 tests
npm run experiments    # re-creates reports/RESULTS.md
```

## What the simulations show

All numbers come from `npm run experiments` and repeat exactly ([`reports/RESULTS.md`](reports/RESULTS.md)).

**1. Axelrod was right: be nice, but hit back.** With no mistakes, the winners never betray first but do retaliate: **Grudger (2.56 points a round)** and **Tit for Tat (2.47)**. "Always Betray" finishes 7th of 9.

**2. Mistakes change everything.** When 5% of moves are flipped by accident, one slip can start an endless feud between two retaliators. The one-off tournament becomes a near-tie: the top four are within 0.05 points, with **Always Betray narrowly first (2.16)**.

**3. But forgiveness wins in the long run.** Over 200 generations with the same 5% mistakes, **Generous Tit for Tat grows from 11% to 74% of the population**. Betrayers do well only while there are trusting players to exploit, and then they die out. This is the classic result: in a noisy world, forgiving beats strict.

**4. The AI learns who deserves trust.** The same Q-learning AI, trained against each opponent separately:

| Opponent | Points per round: start → end of training | What it learned |
|---|---|---|
| 😇 Always Trust | 4.42 → **4.97** | Betray every round: unconditional trust gets exploited |
| 🐢 Tit for Two Tats | 3.37 → **3.96** | Betray, because it forgives too easily |
| 🪞 Tit for Tat | 2.42 → **2.98** | Trust, and even forgive a betrayal |
| 🧊 Grudger | 0.95 → **2.77** | Never betray first: one betrayal ruins everything |
| 😈 Always Betray | 0.83 → **0.99** | Protect itself: never trust |

**5. Reading your strategy.** From just 10 rounds, the detector puts the right strategy at the top, or tied for the top, **98.4%** of the time (320 test games). It names it outright only 50% of the time, and that's honest: against someone who always trusts, Tit for Tat, Grudger and Always Trust make exactly the same moves, so no method could tell them apart.

## How it works

```
src/
├── game.ts         the payoffs (5 / 3 / 1 / 0), matches with optional mistakes, a seeded random generator
├── strategies.ts   8 classic strategies, each a function: "how likely am I to trust, given the history?"
├── tournament.ts   Axelrod round robin + replicator dynamics (evolution)
├── qlearning.ts    the learning AI: a Q-table over 5 situations, trained by trial and error
├── detector.ts     Bayesian inference: which strategy best explains your moves?
└── main.ts         the web app: four tabs, SVG charts, no frameworks
tests/              18 Vitest tests        scripts/   experiments behind this README
```

Writing every strategy as a *probability of trusting* is what makes this simple: the same function drives the game, the tournament, and the Bayesian detector, which needs exactly that probability to score your moves.

## Tech

**TypeScript 7 · Vite 8 · Vitest · Q-learning (reinforcement learning) · Bayesian inference · replicator dynamics · SVG · GitHub Actions · Hugging Face Spaces · Playwright**

**In one sentence, for interviews:** I built a browser game in TypeScript that teaches repeated-game theory: you play the trust game against classic strategies, a Bayesian detector identifies your strategy, a Q-learning agent learns when trust pays, and simulations reproduce Axelrod's result that forgiving strategies win when mistakes happen.

---

*Inspired by "Game Theory: human behaviour, decoded", an infographic by @povofshalinii. Strategies and findings follow Robert Axelrod, The Evolution of Cooperation (1984).*
