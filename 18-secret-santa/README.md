# 18 · Secret Santa Matcher (R + webR + constraint solving + a learned estimate)

**Type your people and your rules (couples, households, "not the same person as last year") and get a fair Secret Santa draw: every valid draw equally likely, which a paper hat can't promise. See the draw as loops of givers, pass the phone round so each person sees only their own match, and run the check that shows how lopsided the hat is. Everything is written in base R and runs in your browser with webR (R compiled to WebAssembly).**

![Secret Santa Matcher demo](demo/demo.gif)

**🎅 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/secret-santa)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/secret-santa-v1)

## The idea in plain English

At a party, Secret Santa is usually a paper hat: everyone draws a slip in turn, and if you pull your own name or your partner's you put it back and draw again; if nobody valid is left for the last person, everyone starts over. That always ends in a valid draw, but **not every valid draw is equally likely**. Whoever draws first has more choice, and the rules push the slips around. In this app's sample group of 8 people (3 couples, 2 "not last year" rules), the hat gives Grace to Farid **22.9%** of the time when the fair chance is **16.4%**.

A fair draw means: list every way to assign givers to recipients that breaks no rule, and pick one of them, each equally likely. For 8 people that's 4,528 draws, so R can simply count them all (exactly) and sample from the count. For an office party of 40 the number is around 10⁴⁷ and exact counting is out of reach, so a small **trained model** estimates it, and that estimate decides how the draw is made.

If the rules make a draw impossible, the app says exactly why, in the words of Hall's theorem: "Asha, Ben and Cara (3 people) can only give to Ella (1 person)".

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/secret-santa](https://huggingface.co/spaces/imraghava/secret-santa). R starts in a couple of seconds. Type one person per line and one rule per line (`Asha & Ben` for a couple, `Grace -> Asha` for "Grace won't give to Asha", `Ella & Farid & Hiro` for a household), press **Draw names**, then tap a name to see who that person buys for. **Show the whole draw** is the organiser's view. The **Is the hat fair?** tab runs 2,000 paper-hat draws and 2,000 app draws on your own group and compares them with the exact chances. Nothing you type leaves your browser.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). After the first visit it works offline, R included. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/secret-santa-v1).

**On your computer** (Node 20+; native R 4 is optional):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/18-secret-santa
npm ci                                   # webR (R in WebAssembly) and Capacitor
scripts/test.sh                          # 16 tests, in native R if you have it, otherwise in webR under Node
scripts/test.sh --train                  # re-train first: a few minutes in native R, about 10 in webR
python3 scripts/build_site.py && python3 -m http.server -d dist 8018   # then open http://localhost:8018
```

## How it works

**The puzzle.** People are rows (givers) and columns (recipients) of a TRUE/FALSE matrix of allowed pairs; a valid draw is a perfect matching in it. All of it is in [`R/santa.R`](R/santa.R), base R with no packages.

1. **Can it be done?** Kuhn's augmenting-path algorithm finds a matching. If it can't cover everyone, the people reachable by alternating paths from the unmatched givers form a group with fewer allowed recipients than members, which is the plain-English reason the app shows (Hall's theorem).
2. **Count exactly (up to 18 people).** Dynamic programming over subsets of recipients: the number of ways to give the first *k* givers exactly the recipients in a set. Every value is a whole number below 2⁵³, so the count is exact (Ryser's permanent formula would lose digits to cancellation at this size).
3. **Sample exactly.** Walk the same table backwards: the last giver takes recipient *j* with probability (ways for the others without *j*) / (all ways), and so on. Each valid draw comes out with probability exactly 1 / count.
4. **Exact chances.** A second, backward table gives the true probability of every pairing, which the fairness check compares with.
5. **Big groups (over 18).** Shuffle at random and keep the first shuffle that breaks no rule: still exactly uniform, and fast when a fair share of shuffles is valid (median 12.3% for the simulated 20–40-person groups). If too few are valid, a Markov chain of swaps and three-way rotations mixes a valid draw instead.

**The ML part: estimating how many draws are valid** ([`R/features.R`](R/features.R), [`train/train.R`](train/train.R)). For a big group nobody can count the valid draws, but the app needs the number: it chooses between the two big-group methods and shows the "bits of secrecy" (log₂ of the count). The target is the log of the share of random shuffles that break no rule.

- **Two textbook estimates are the baselines.** *Poisson:* each forbidden (giver, recipient) cell is hit with chance 1/n, roughly independently, so the share is about e^(−forbidden / n). *Row product:* each giver independently lands on one of their allowed recipients, so the share is about ∏ (allowed_i / n).
- **The model** is a linear regression (`lm`) that learns a correction to the row product from features that fade as the group grows: the column-vs-row product gap, two-way exclusions (couples, households) per person, and the Poisson and row-product terms divided by n and n², plus 1/n and 1/n².
- **Data.** There's no public dataset of real Secret Santa rule lists, so the groups are simulated ([`R/simulate.R`](R/simulate.R)): couples (up to 80% of people), households of 3–4, "not the same as last year" for 90% of people in half the groups, a few one-off requests, and 15% heavily constrained groups. Labels are exact counts. **3,000 training groups (4–16 people), 300 dev groups (17–18) and 1,500 + 150 test groups (4–16 and 19–20)**, all drawn separately.
- **Model choice on dev only.** Five candidate feature sets (including the row product alone, with no learning) × three weightings (equal, n, n²) were compared on the 17–18-person dev groups, the biggest sizes that can still be counted, because the app uses the estimate above that. The winner: the 10-term correction with n² weights (dev error 0.041 bits vs 0.077 for the row product alone). The test groups were scored once, at the end.
- **Beyond exact counting.** 60 simulated groups of 20–40 people were checked against a Monte Carlo estimate from 50,000 random shuffles each, for the 51 groups with at least 50 valid shuffles.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md). Error in bits: |log₂(estimate) − log₂(true count)|; 1 bit means off by a factor of 2.

| Estimate | Held-out, 4–16 people (1,500 groups) | Bigger than training, 19–20 people (150, exact) | 20–40 people (51, vs Monte Carlo) |
|---|---|---|---|
| Poisson rule of thumb | 0.76 bits | 0.55 bits | 0.08 bits |
| Row product | 0.24 bits | 0.05 bits | 0.04 bits |
| **Learned model** | **0.13 bits** (98.7% within 1 bit) | **0.03 bits** | **0.02 bits** |

**Fairness** on 40 held-out simulated groups of 5–9 people, 2,000 draws each, compared with the exact chances. *Largest gap*: the biggest difference, over all giver–recipient pairs, between how often the pair came up and its fair chance, in percentage points.

| Method | Mean largest gap | Worst group | Groups with a gap over 5 points |
|---|---|---|---|
| Paper hat (redraw if invalid, restart if stuck) | 10.2 | 21.4 | 97.5% |
| **This app, exact sampler (up to 18 people)** | **2.0** | 3.0 | 0.0% |
| Swap chain (the fallback for big, tightly ruled groups) | 2.9 | 33.3 | 2.5% |

- The learned correction halves the row product's error on the sizes it was trained on, and stays ahead on groups bigger than any it saw, which is where the app uses it.
- The exact sampler is uniform by construction; its 2.0-point gap is just the noise of 2,000 draws. The hat is off by more than 5 points in 39 of 40 groups.
- **The swap chain failed to mix in 1 of the 40 groups** (a 33.3-point gap): with some tight rule sets, swaps and three-way rotations can't reach every valid draw. It's only used when a group is over 18 people *and* so constrained that fewer than about 1 in 10,000 shuffles is valid; the app says when it was used.

## Honest limitations

- **The groups are simulated.** I wrote the rules for couples, households and last year's pairs. The estimator is tested on held-out groups from the same simulator, not on real party lists; real rule sets could look different.
- **The 20–40-person check is against Monte Carlo**, itself a little noisy (50,000 shuffles), and only covers the 51 of 60 groups loose enough to measure that way, which are exactly the groups where the app shuffles rather than using the swap chain.
- **The swap chain is not proven to reach every valid draw**, and in one test group it didn't (see above). Groups over 18 people with very tight rules are the weak spot.
- **"Fair" means uniform over valid draws given the rules you typed.** It doesn't stop anyone peeking at the organiser view.
- **webR is big**: the first visit downloads about 45 MB (R itself), cached after that.

## How it's built

```
R/                     the app's logic in base R (runs in native R, in webR under Node, and in the browser)
├── santa.R            parsing, matching, Hall's theorem, exact counting and sampling, hat, rejection, swap chain
├── features.R         features and the count estimator
├── trained.R          the trained coefficients (written by train/train.R)
├── simulate.R         simulated groups for training and tests
├── api.R              what the page calls: santa_draw(), santa_fairness()
└── json.R             a tiny JSON writer (no packages)
train/train.R          trains, chooses on dev, tests once, runs the fairness test, writes reports/ and R/trained.R
tests/run_tests.R      16 tests (brute force checks, chi-square uniformity, Hall's theorem, the app's answers)
web/                   the page (HTML, CSS, a little JavaScript that only draws), PWA manifest, service worker, icons
scripts/               rscript.mjs (run R files with webR in Node), test, build, browser check, results checks, icons
```

**R in the browser.** The site ships webR from its npm package (no CDN), so it works offline and inside the Android app. The page loads the five R files into webR and calls `santa_draw()` / `santa_fairness()`; R returns JSON and JavaScript draws the SVG. `scripts/rscript.mjs` runs any R script with the same webR under Node, so this was built and tested without a native R install.

**CI.** GitHub Actions ([`secret-santa.yml`](../.github/workflows/secret-santa.yml)) runs the tests in native R and in webR, re-trains from scratch in native R and checks the results and coefficients match the committed ones, builds the site, opens it in Chromium (draws, reveals, the impossible case, the fairness check), deploys to Hugging Face, checks the live Space, and builds the Android APK with Capacitor.

## Tech

**R 4 (base R, no packages) · webR (WebAssembly) · bipartite matching (augmenting paths) · Hall's theorem · subset dynamic programming · exact uniform sampling · rejection sampling · MCMC · linear regression (`lm`) · Monte Carlo · PWA · Capacitor (Android) · Playwright · GitHub Actions · Hugging Face Spaces**

**In one sentence, for interviews:** I built a Secret Santa matcher in R that runs in the browser with webR: it counts every valid draw exactly with subset dynamic programming and samples one uniformly, explains impossible rule sets with Hall's theorem, and uses a regression trained in R to estimate the count for big groups (0.03 bits of error on groups bigger than any it trained on, vs 0.05 for the best rule of thumb), while showing that a paper hat is off by 10 percentage points on average.
