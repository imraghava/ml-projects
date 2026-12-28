# 21 · Connect Four vs AI (Lua + Fengari + minimax with a learned evaluation)

**Play Connect Four against an AI that looks ahead with minimax search and alpha-beta pruning, and judges the positions it can't see past with a logistic-regression model it learned from 3,000 self-play games. Pick one of five levels, ask for a hint, watch the learned model play the hand-written baseline, or race plain minimax against alpha-beta. Everything is plain Lua, running in your browser with Fengari (Lua 5.3 written in JavaScript).**

![Connect Four vs AI demo](demo/demo.gif)

**🔴 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/connect-four)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/connect-four-v1)

## The idea in plain English

A game AI has two jobs. First, **look ahead**: try every column, every reply, every reply to that, a few moves deep, and assume the other player always picks what hurts you most. That is **minimax**. **Alpha-beta pruning** makes it fast: once one reply proves a move is worse than one you already have, the other replies to it don't need checking, and trying the centre columns first finds the good moves early so even more can be skipped.

Second, **judge the position where the look-ahead stops**. Unless the search sees a forced four-in-a-row, someone has to say who is ahead. Most tutorials use a hand-written score: points for open threes and twos, points for the centre column. This project **learns** that judgement instead. A logistic regression looks at 13 features of the board and predicts who goes on to win. One feature group is the idea strong Connect Four players use: **where the unfinished fours sit**. Red, who moves first, wants its threats on odd rows (1, 3, 5) and yellow wants them on even rows, because of who is forced to play underneath them as the board fills up. Nobody told the model that. It learned a weight of **0.558** for red threats on odd rows and **0.083** for red threats on even rows.

Then the honest test: same search, same depth, only the judgement differs. The learned model plays the hand-written score from 100 openings it never saw, once with each colour.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/connect-four](https://huggingface.co/spaces/imraghava/connect-four). The whole app is about 350 kB and starts in a fraction of a second.

- **Play:** tap a column. Choose Beginner (1 move ahead, 30% random moves) up to Expert (8 moves ahead), who starts, and whether the AI uses the learned model or the hand-written score. The panel shows who the model thinks is winning, and what the AI saw: how many positions it searched and its score for every column. **Hint** looks 6 moves ahead for you.
- **AI vs AI:** the learned model against the hand-written score from 4 random opening moves, swapping colours every game, with a running tally.
- **How it works:** race plain minimax, alpha-beta, and centre-first alpha-beta on your current position, and the full measured results.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). It works offline after the first visit. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/connect-four-v1).

**On your computer** (Lua 5.3 or 5.4, and Node 22+):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/21-connect-four
npm ci                       # Fengari (Lua in JavaScript) and Capacitor
scripts/test.sh --train      # train and measure (about 5 minutes), then 15 tests in native Lua and in Fengari
python3 scripts/build_site.py && python3 -m http.server -d dist 8021   # then open http://localhost:8021
```

## How it works

All of it is plain Lua with no libraries ([`lib/connect4/`](lib/connect4)), written to run the same in native Lua 5.4 and in Fengari's Lua 5.3 (Fengari's integers are 32-bit, so the random number generator works in exact floating point).

1. **The board** ([`board.lua`](lib/connect4/board.lua)): 7 × 6 cells, play/undo, win detection through the last move, and the 69 lines of four.
2. **The features** ([`features.lua`](lib/connect4/features.lua)): for each player, open twos and open threes (lines the other player has no disc in), discs in the centre column, threats (empty cells that would finish an open three) on odd and on even rows, threats that can be played right now, and whose turn it is. Always from red's point of view.
3. **The baseline evaluation**: the weights from a widely used minimax tutorial: +5 per own open three, +2 per own open two, −4 per opponent open three, +3 per own disc in the centre column.
4. **The search** ([`search.lua`](lib/connect4/search.lua)): negamax (minimax where my score is minus yours) with alpha-beta pruning and centre-first move ordering; a sooner forced win scores higher than a later one.
5. **Training data** ([`train.lua`](train/train.lua)): 3,000 self-play games between two noisy players (the hand-written evaluation, 3 moves ahead, 15% random moves for variety). Each of the 70,151 positions is labelled with how that game ended for red: 1 win, 0.5 draw, 0 loss.
6. **The model** ([`logreg.lua`](lib/connect4/logreg.lua)): logistic regression written from scratch, fitted with Newton's method on standardised features. The L2 penalty was chosen on validation games 2,401-3,000 (all values from 0.01 to 10 were within 0.0001 bits; 0.01 won), then the model was refit on all 3,000 games. Weights are rounded to 6 decimals so play doesn't depend on the last bits of `exp()` on a given machine. The search uses the model's logit as its score.
7. **Choosing the training recipe** ([`tune_data.sh`](train/tune_data.sh), [`DATA_TUNING.md`](reports/DATA_TUNING.md)): four ways of generating the games were compared on 50 **tuning** openings (never the test openings). The first recipe scored best (54.5% mean at depths 1-4) and is the default; deeper data players (4 moves ahead, 5% random) did far worse (24.2%).
8. **Held-out tests, run once**: 1,000 new self-play games (seeds 100001-101000) for prediction, and 100 new random 4-move openings (seeds 200001+) for the duels, each played once with each colour at every depth from 1 to 6.

**Lua in the browser.** The page runs Fengari in a Web Worker. JavaScript sends a JSON request (the moves so far, the level), Lua answers with JSON (its move, the scores per column, positions searched), and JavaScript only draws. The build script bundles the Lua modules into one file through `package.preload`. In my timing Fengari is more than 20 times slower than native Lua, so the Expert level (8 moves ahead) can take a few seconds early in the game.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md), written by [`train/train.lua`](train/train.lua). CI re-trains from scratch and checks the numbers match.

**Learned vs hand-written evaluation: same search, same depth, 100 held-out openings × 2 colours (200 games per depth).** Score = wins + half the draws.

| Look-ahead (moves) | Learned wins | Draws | Hand-written wins | Learned score |
|---|---|---|---|---|
| 1 | 68 | 22 | 110 | 39.5% |
| 2 | 109 | 14 | 77 | **58.0%** |
| 3 | 120 | 17 | 63 | **64.3%** |
| 4 | 101 | 7 | 92 | 52.3% |
| 5 | 122 | 28 | 50 | **68.0%** |
| 6 | 117 | 13 | 70 | **61.8%** |

**Who goes on to win? 21,964 positions from 1,000 held-out self-play games.**

| Predictor | Log loss (bits, lower is better) | Accuracy on decisive games |
|---|---|---|
| Always the average | 0.9995 | 54.0% |
| Hand-written score (calibrated with a logistic fit on training games) | 0.9360 | 61.3% |
| **Learned model** | **0.9349** | **61.4%** |

**Positions visited to choose one move** (mean over 20 test positions):

| Depth | Plain minimax | Alpha-beta, left to right | Alpha-beta, centre first |
|---|---|---|---|
| 4 | 2,253 | 774 | 314 |
| 5 | 13,364 | 3,195 | 946 |
| 6 | 88,775 | 11,702 | 2,312 |
| 8 | (not run) | 145,726 | 17,152 |

**Levels against a random player** (100 games each): Beginner wins 99.0%, Easy, Medium and Hard 100.0%.

- With 2 or more moves of look-ahead, the learned evaluation beats the hand-written one at every depth tested: 58.0% to 68.0% of the points at depths 2, 3, 5 and 6, and a near tie (52.3%) at depth 4.
- **At depth 1 it loses (39.5%).** My best guess, not tested: with only one move of look-ahead, the hand-written score's heavy −4 for the opponent's open threes works like a built-in defence, and the learned weights don't copy it. Once the search handles the short-range tactics itself, the learned weights do better.
- As a pure predictor of who wins, the learned model is only a hair better than the calibrated hand-written score (0.9349 vs 0.9360 bits). The labels come from noisy games, where a lot is decided by later random moves, so neither can predict much. What makes the difference in play is **which features it weighs**, above all the odd-row threats.
- Alpha-beta returns exactly the same move and score as minimax (a test checks it on 20 searches), and centre-first ordering cuts the depth-6 search from 88,775 positions to 2,312.

## Honest limitations

- **Labels from weak, noisy play.** Positions are labelled by how games between bots with 15% random moves ended, not by perfect play (Connect Four is solved; a perfect solver was too slow to build into this project). The "who's winning" meter is calibrated to those bots, not to you.
- **One baseline.** The duels are against one popular hand-written score. A better-tuned hand evaluation, or a perfect-play solver, would be a harder opponent.
- **The data recipe was chosen by playing strength** on 50 separate tuning openings (four recipes tried); the test openings and test games were never used for any choice.
- **The learned model loses at depth 1**, so the Beginner level (depth 1, 30% random moves) plays with it anyway: it's meant to be easy.
- **No transposition table or iterative deepening**: the search is the textbook one so the node counts are easy to follow, which keeps Expert to 8 moves.
- **Fengari is MIT-licensed**; this project's code is MIT too.

## How it's built

```
lib/connect4/          the app in plain Lua (no libraries): runs in native Lua 5.4 and in Fengari's Lua 5.3
├── board.lua          the 7 x 6 board, play/undo, wins, the 69 lines of four
├── features.lua       the 13 features, the hand-written baseline score, the learned evaluation
├── search.lua         negamax with alpha-beta pruning and centre-first move ordering
├── logreg.lua         logistic regression fitted with Newton's method (soft labels, L2)
├── players.lua        search and random players, difficulty levels, self-play games
├── rng.lua            Park-Miller random numbers in exact floating point
├── json.lua           JSON for talking to the page
└── app.lua            what the page calls (JSON in, JSON out)
train/train.lua        self-play data, training, held-out games and openings, pruning counts; writes reports/ and build/model.json
train/tune_data.sh     compares four data recipes on tuning openings (reports/DATA_TUNING.md)
tests/run_tests.lua    15 tests (wins in all four directions, illegal moves, undo, RNG check value, feature counts,
                       alpha-beta = minimax, logistic regression recovers known weights, JSON, app API, native = Fengari fingerprint)
web/                   page, Web Worker, styles, PWA manifest, service worker, icons
scripts/               lua.mjs (run Lua files with Fengari in Node), build, browser check, results check, icons
```

**CI.** GitHub Actions ([`connect-four.yml`](../.github/workflows/connect-four.yml)) runs the tests in native Lua and in Fengari, re-trains from scratch and checks the results match the committed ones, builds the site, opens it in Chromium (a hint, a full game against the AI, an AI-vs-AI game, the search race, the results), deploys to Hugging Face, checks the live Space, and builds the Android APK with Capacitor.

## Tech

**Lua 5.3/5.4 (no libraries) · Fengari (Lua in JavaScript) · Web Worker · minimax · alpha-beta pruning · move ordering · logistic regression (Newton's method) · self-play data · game AI · PWA · Capacitor (Android) · Playwright · GitHub Actions · Hugging Face Spaces**

**In one sentence, for interviews:** I built a Connect Four AI in plain Lua that runs in the browser, where minimax with alpha-beta pruning searches ahead and a logistic regression trained on 70,000 self-play positions judges the board, and with the same search depth the learned evaluation beats a popular hand-written one at depths 2 to 6 (up to 68.0% of the points on 100 held-out openings) while centre-first pruning cuts a 6-move search from 88,775 positions to 2,312.
