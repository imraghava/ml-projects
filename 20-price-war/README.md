# 20 · Price War Simulator (PHP + php-wasm + multi-agent Q-learning)

**Two AI shops sell the same kind of product and learn their prices by trial and error. Nobody tells them to work together. Watch them learn, run the economists' undercut test to see whether one shop punishes the other for cutting its price, or run a shop yourself against a trained AI. The learning is Q-learning written from scratch in PHP, and the same PHP runs in your browser with php-wasm (PHP compiled to WebAssembly).**

![Price War Simulator demo](demo/demo.gif)

**🏷️ [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/price-war)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/price-war-v1)

## The idea in plain English

Two shops, one street. If both charge a high price, both do well. But each one is tempted to undercut: for a while it steals the other's customers. If both give in, they slide down to the **competitive price**, the one where neither can gain by changing its price alone (game theorists call it the Nash equilibrium). That is the price war.

Shops that agree to keep prices high form a cartel, which is illegal. But what if nobody agrees to anything, and each shop just runs a pricing algorithm that learns from experience what makes money? That is the question of a well-known economics paper (Calvano, Calzolari, Denicolò and Pastorello, *American Economic Review*, 2020), and this project rebuilds its experiment so you can watch it happen.

Each shop is a **Q-learning** agent. It remembers last round's two prices and keeps a table of how much profit (now and later) it expects from each price it could charge next. After every round it nudges that number toward what actually happened. At first it tries prices at random; little by little it stops experimenting and plays what it has learned.

The result: the two shops end up charging far more than the competitive price, and when one of them is forced to undercut, the other **punishes it** with a price cut of its own and then both drift back up. That reward-and-punishment pattern is what economists mean by tacit collusion, and it was learned, not programmed.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/price-war](https://huggingface.co/spaces/imraghava/price-war). PHP (about 18 MB the first time) starts in under a second once downloaded.

- **Watch them learn:** press **Train two shops**. About a million rounds run in a few seconds, and the chart shows each shop's average price climbing from the competitive line toward the monopoly line. Change the learning rate, how fast exploration fades, the seed, or switch memory off.
- **Undercut test:** press **Undercut!** to make Shop A secretly cut its price for one round and watch what Shop B does next. The dashed lines are the average over 100 test pairs.
- **Run a shop yourself:** you are Shop B against a trained AI. Pick a price each round. Match it and you both do well; undercut it and see what happens next.
- **How it works:** the method and the full results.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). After the first visit it works offline, PHP included. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/price-war-v1).

**On your computer** (PHP 8.1+ and Node 24+):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/20-price-war
npm ci                       # php-wasm (PHP in WebAssembly), Vite and Capacitor
scripts/test.sh --train      # train and test (about 80 s with PHP's JIT), then 13 tests in PHP and in php-wasm
python3 scripts/build_site.py && python3 -m http.server -d dist 8020   # then open http://localhost:8020
```

## How it works

All of it is plain PHP 8 with no Composer packages ([`lib/PriceWar/`](lib/PriceWar)), so the same files run in native PHP, in php-wasm under Node, and in the browser.

1. **The market** ([`Market.php`](lib/PriceWar/Market.php)): logit demand, the paper's baseline. Each item costs $1.00 to make; a shop selling at price p to a share q of 100 customers makes 100·(p − 1)·q. The competitive (Nash) price is **$1.473** and the monopoly price, the one a cartel would charge, is **$1.925**. Each shop chooses one of 15 prices from $1.428 to $1.970.
2. **The learners** ([`Session.php`](lib/PriceWar/Session.php)): two Q-learning shops with one round of memory (225 situations × 15 prices). Update `Q(s, a) ← (1 − α) Q(s, a) + α (profit + 0.95 · max Q(s′, ·))`, exploration with probability e^(−βt), and training stops when neither shop's best price in any situation has changed for 25,000 rounds. A built-in Park-Miller random number generator keeps every session reproducible and resumable, so training can run in chunks in the browser and give exactly the same answer as native PHP (a test checks a fingerprint of the learned tables in both).
3. **Choosing the settings on tuning seeds 1 to 25** ([`train.php`](train/train.php)): 5 learning rates × 3 exploration speeds. The rule, fixed before training: the highest mean profit among settings where at least 90% of runs settle. Winner: **α = 0.10, β = 5 × 10⁻⁶** (about 1.2 million rounds per run).
4. **The held-out test, seeds 1001 to 1100, run once.** For each run: where the shops end up with exploration off (often a short cycle of prices), their **profit gain** (0% = the competitive profit, 100% = a monopoly's), and the **undercut test**: in the final cycle, Shop A plays the price that earns the most this round against Shop B's price, then both go back to their learned rules for 15 rounds.
5. **Baselines:** both shops always at the competitive price (0% by definition); two **best-response bots** that each round pick the price that earns most against the other's last price (the textbook route to the price war); and the same Q-learners **without memory**, which can't react to anything.
6. **Rivals they never met** ([`Bots.php`](lib/PriceWar/Bots.php)): a trained shop, frozen, plays 200 rounds against five fixed rules it never trained with, compared with a shop that simply charges the competitive price against the same rule.

**PHP in the browser.** The page runs PHP 8.3 from WordPress Playground's php-wasm packages in a Web Worker (Vite bundles it; only the PHP 8.3 build is kept, one 18 MB `.wasm`). JavaScript sends a JSON request, PHP answers with JSON, and JavaScript only draws. A training session is saved between calls with `serialize()`, because each call is a fresh PHP request. In Chromium it runs about 450,000 rounds a second, so a full training run takes 2 to 3 seconds.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md), written by [`train/train.php`](train/train.php). CI re-trains from scratch and checks the numbers match.

**Held-out test: 100 fresh pairs of shops.**

| Pricing method | Profit gain (95% CI) | Mean price | Punish a one-round cut | The cut pays off |
|---|---|---|---|---|
| Always the competitive price | 0% | $1.473 | | |
| Two best-response bots (textbook baseline) | 10.2% (± 0.6) | $1.501 | n/a | n/a |
| Q-learning shops without memory | 96.4% (± 0.7) | $1.864 | 0% | 100% |
| **Q-learning shops that remember last round's prices** | **86.5%** (± 2.0) | **$1.810** | **81%** | **13%** |
| Monopoly / cartel (reference) | 100% | $1.925 | | |

All 100 runs settled. On average both shops are back on their old prices 4.7 rounds after the cut. The average undercut response over the 100 pairs: Shop B's price goes from $1.81 before the cut to $1.60 the round after, then climbs back.

**Against rivals they never trained with** (profit per round per 100 customers, 200 rounds, mean over the 100 trained shops):

| Rival (fixed rule) | Trained shop | Competitive-price shop |
|---|---|---|
| Always the competitive price | $21.16 | $22.02 |
| Always the monopoly price | $38.16 | $36.61 |
| Undercutter (one step below your last price) | $23.06 | $22.02 |
| Copycat (charges your last price) | $23.96 | $22.02 |
| Best response to your last price | $22.54 | $22.02 |

- Learning shops keep prices far above the competitive level: 86.5% of the way from the competitive profit to a monopoly's, against 10.2% for best-response bots.
- **High prices alone don't prove collusion.** Shops without memory end even higher (96.4%), but they cannot punish anyone, and a one-round cut pays off every time: their prices are high only because they stopped experimenting before learning that undercutting pays. Shops with memory punish 81% of cuts, and the cut pays in only 13%. That threat is what makes the high prices stable, and it is the paper's main finding, reproduced here.
- Against rules it never met, the trained shop beats a plain competitive-price shop against four of the five, but does slightly worse ($21.16 vs $22.02) against a rival who always charges the competitive price: it was tuned to a rival like itself.

## Honest limitations

- **Simulated market.** Logit demand with the paper's textbook parameters, not real shop data. Every number comes from simulated runs.
- **Small on purpose.** 15 prices and one round of memory, so a run trains in seconds in a browser. The paper uses the same 15 prices; richer markets (more shops, more memory, changing demand) are not tested here.
- **Settings chosen for profit.** α and β were picked on separate tuning seeds by the rule that a shop owner would use (most profit); other settings give 72% to 85% on the tuning seeds (see RESULTS.md). The test seeds were never used for any choice.
- **Both shops learn at the same time with the same algorithm.** A real rival might not, and the duels show the learned rules don't carry over perfectly.
- **"Converged" means the learned rules stopped changing** for 25,000 rounds, not that they are the best possible responses.
- **php-wasm is GPL-licensed** (WordPress Playground); this project's own code is MIT, and the built site bundles php-wasm unmodified.

## How it's built

```
lib/PriceWar/          the app in plain PHP 8 (no Composer): runs in native PHP, in php-wasm under Node, and in the browser
├── Market.php         logit demand, competitive and monopoly prices, the price grid and profit table
├── Session.php        two Q-learning shops: training in resumable chunks, the long-run outcome, the undercut test
├── Bots.php           fixed pricing rules, best-response bots, duels with trained shops
├── Json.php           JSON helpers
└── App.php            what the page calls (JSON in, JSON out)
train/train.php        tunes on seeds 1-25, tests once on 1001-1100, writes reports/ and build/agents.json
tests/run_tests.php    13 tests (published Nash and monopoly prices, Nash check, RNG check value, a hand-checked
                       Q update, greedy-table invariant, pause/resume and native = wasm fingerprint, baselines, API)
web/                   page, Web Worker, styles, PWA manifest, service worker, icons; vite.config.js keeps only PHP 8.3
scripts/               php.mjs (run PHP files with php-wasm in Node), build, browser check, results check, icons
```

**CI.** GitHub Actions ([`price-war.yml`](../.github/workflows/price-war.yml)) runs the tests in native PHP and in php-wasm, re-trains from scratch and checks the results match the committed ones, builds the site, opens it in Chromium (live training, the undercut test, five rounds against a trained shop, How it works), deploys to Hugging Face, checks the live Space, and builds the Android APK with Capacitor.

## Tech

**PHP 8.3 (no Composer) · php-wasm (WebAssembly, WordPress Playground) · Web Worker · Vite · multi-agent reinforcement learning · Q-learning · game theory (Bertrand competition, Nash equilibrium, tacit collusion) · logit demand · PWA · Capacitor (Android) · Playwright · GitHub Actions · Hugging Face Spaces**

**In one sentence, for interviews:** I rebuilt the AER 2020 "algorithmic collusion" experiment in plain PHP running in the browser via WebAssembly: two Q-learning shops reach 86.5% of monopoly profit on 100 held-out runs (vs 10% for best-response bots), and the undercut test shows why: 81% punish a price cut, while memoryless learners reach high prices with no punishment at all, so high prices alone don't prove collusion.
