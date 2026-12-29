# 24 · Tragedy of the Commons (Scala + Scala.js + Q-learning)

**Five AI fishers share one lake. Each is a Q-learning agent that only tries to make money for itself, and with no rules they empty the lake in 37% of held-out lakes. A rule finder trains them under 23 rule settings (quotas, taxes, inspections with fines, closed seasons) and picks the one that keeps the fish and the money: a catch quota of 20% a season, with no collapses and 3.4 times the money. Everything is plain Scala, running in your browser with Scala.js.**

![Tragedy of the Commons demo](demo/demo.gif)

**🎣 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/tragedy-commons)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/tragedy-commons-v1)

## The idea in plain English

A lake is shared by five fishers. Fish regrow fastest when the lake is about half full, so if everyone takes a little, there is fish forever. But a boat is cheap: it costs 0.3 a season and catches 4% of the fish, so for each fisher on their own, **one more boat always pays**, right up until the lake is nearly empty. The cost of overfishing is shared by all five, the extra catch is yours. That is the **tragedy of the commons** (game theory: a many-player prisoner's dilemma), and below 10 tonnes this lake can't recover.

Each fisher here is a separate **Q-learning** agent. It sees only how full the lake is (in 10-tonne bands), picks 0 to 3 boats, and gets its own profit as the reward. It never talks to the others. It learns by playing 4,000 practice lakes of 50 seasons.

Then a **rule finder** asks: which rule should the lake have? It trains three separate groups of fishers under each of 23 settings of five rules (no rules, a catch quota, a landing tax, a one-boat limit with inspections and fines, a closed season when fish are low), picks each rule's best setting on 100 validation lakes, and measures the picks once on 200 test lakes it never used. Two baselines fish the same lakes with the same weather: **myopic fishers** who send whatever pays this season, and five fishers who keep **a promise of one boat each** with nobody checking.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/tragedy-commons](https://huggingface.co/spaces/imraghava/tragedy-commons). The whole app is about 600 kB (most of it the Scala code compiled to JavaScript) and trains five fishers in well under a second.

- **The lake:** pick a rule and a setting and press **Train 5 AI fishers**. The learning curve shows how often their practice lakes collapsed; the table shows what each fisher learned (boats by fish in the lake). Then **Fish a new lake** and watch 50 seasons, and see the same lake fished by the trained AI, by myopic fishers and by one-boat promise keepers.
- **You fish:** take the place of fisher 1 next to four trained AI fishers. Choose your boats each season and see whether being greedy pays.
- **Results:** the measured tables below, and every setting the rule finder tried.

The fishers trained in the page are group 1 of the measured results (same code, same seed): a fingerprint check in the header confirms the browser's training matches the JVM's bit for bit.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). It works offline after the first visit. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/tragedy-commons-v1).

**On your computer** (Java 17+; the script downloads the official Scala 3 release from GitHub on first run):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/24-tragedy-commons
scripts/test.sh --train      # train and measure every rule (about 10 seconds), then 15 tests on the JVM
# the browser build needs scala-cli (https://scala-cli.virtuslab.org):
scala-cli --power package --js --js-module-kind es --js-mode release core js --main-class Main -o build/commons.js -f
python3 scripts/build_site.py && python3 -m http.server -d dist 8024   # then open http://localhost:8024
```

## How it works

All of it is plain Scala 3 with no libraries ([`core/commons/`](core/commons)), written to give exactly the same numbers on the JVM and in Scala.js.

1. **The lake** ([`World.scala`](core/commons/World.scala)): up to 100 tonnes, logistic regrowth at rate 0.5 (fastest at 50 tonnes), each season's regrowth multiplied by a random 0.6-1.4 (good and bad years). Fewer than 10 tonnes after a season is a collapse and ends the lake. Lakes start with 40-100 tonnes.
2. **A season**: each fisher sends 0-3 boats; a boat catches 4% of the fish and costs 0.3; a tonne sells for 1. The rule is applied, then the fish regrow. Every season draws the same random numbers whatever the rule, so rules and fishers are compared on exactly the same luck.
3. **The rules**: a *catch quota* lets each fisher land at most an equal share of a fixed percent of the fish; a *landing tax* charges per tonne; *fines*: one boat each, half the time an inspector checks, and each extra boat found is fined; a *closed season* bans fishing below a stock level. Taxes and fines are shared back out equally, so they move money between fishers but don't change the group's total.
4. **The AI** ([`Agents.scala`](core/commons/Agents.scala)): five independent tabular Q-learning agents, state = stock in 11 bands, actions = 0-3 boats, reward = own profit, learning rate 0.1, discount 0.95, exploration from 30% down to 2% over the first 80% of 4,000 practice lakes. A collapse is a true ending (no future value); the 50-season limit is not.
5. **Baselines**: myopic fishers send the number of boats that makes them the most money this season (counting the quota, the tax and the expected fine); the one-boat promise is a reference for "if only everyone behaved".
6. **The rule finder** ([`Experiment.scala`](core/commons/Experiment.scala), [`Train.scala`](train/Train.scala)): 23 settings × 3 training seeds; the best setting of each rule by mean total profit on validation lakes 10001-10100; the five picks measured once on test lakes 20001-20200.

**Scala in the browser.** Scala.js compiles the same `core/` code to one JavaScript file; [`js/Api.scala`](js/Api.scala) exports a `Commons` object to the page, which sends plain values and gets JSON back, and [`web/app.js`](web/app.js) only draws. The random numbers are 32-bit integer arithmetic (Mulberry32) and the numbers are formatted by hand, so the JVM and the browser agree exactly; a test checks the fingerprint of a training run on both.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md), written by [`train/Train.scala`](train/Train.scala). CI re-trains from scratch and checks the numbers match.

**200 held-out test lakes.** Learned = 3 groups of 5 trained fishers per rule (600 runs). Profit = all five fishers over 50 seasons.

| Rule (setting chosen on validation lakes) | Learned fishers: lakes collapsed | Learned: profit | Learned: fish left | Myopic fishers: lakes collapsed | Myopic: profit |
|---|---|---|---|---|---|
| Open access (no rules) | 37.0% | 162.9 | 10.8 | 100.0% | 65.2 |
| **Catch quota: 20% of the fish a season** | **0.0%** | **549.3** | 62.7 | 0.0% | 548.6 |
| Landing tax: 0.50 per tonne | 0.0% | 425.3 | 38.7 | 100.0% | 75.5 |
| One boat each, inspected, fine 8.0 per extra boat | 0.0% | 548.7 | 62.6 | 0.0% | 548.6 |
| Closed season below 60 tonnes | 0.0% | 518.1 | 52.3 | 0.0% | 518.2 |
| Reference: everyone keeps a promise of one boat, no rules | 0.0% | 548.6 | 62.6 | | |

- **With no rules, the tragedy happens.** Myopic fishers empty all 200 lakes, on average by season 3.8. The learning fishers do better, because a collapse ends their future income, but each one's restraint mostly helps the other four: they still empty 37.0% of lakes (by season 9.2 on average) and make 162.9.
- **The rule finder's pick is a 20% catch quota**: no collapses and 549.3, **3.4 times** the money of no rules. 20% is close to what textbook fisheries science would suggest (the catch that keeps this lake near half full), but nobody told the finder that; 10% and 15% left fish unused, 25% and more overfished.
- **Under a binding quota, learning adds almost nothing** (549.3 vs 548.6 for myopic fishers): the rule does the work. The rules where the learners matter are the soft ones: with a 0.50 landing tax, myopic fishers still empty every lake, while the learners keep the fish and make 425.3.
- **Fines work only when they are big enough.** On the validation lakes, with a fine of 0.5 the learners sent a second or third boat 42.7% of the time; with a fine of 8 (expected fine 4, more than an extra boat earns) it was 0.1%, and the result matches the honest promise (548.7 vs 548.6).
- **Learning curve** (open access, group 1, while still exploring): 53.0% of practice lakes collapsed around lake 800, 14.0% in the last 200 of 4,000.

## Honest limitations

- **Everything is simulated.** The lake, its growth, the prices, the costs and the rules are made-up numbers chosen to make the dilemma real (a boat pays for itself down to 7.5 tonnes, below the 10-tonne collapse point). Real fisheries have many more species, fleets, prices and politics.
- **Choices were made on validation lakes**, and the test lakes were used once for the five picks. The candidate grids are mine; the best closed season (60 tonnes) is at the edge of its grid, so a higher threshold might do better.
- **Simple learners.** Tabular Q-learning with one state (the stock band), no memory of what others did, no communication. Smarter agents could learn to punish overfishing (as in project 20) and might manage without rules.
- **Profit is the only goal.** Fish left at the end has no value in the score, so the finder prefers rules that use the lake fully; a conservation goal would choose differently.
- **Enforcement is free and perfect when it happens**: inspections cost nothing and catch every extra boat they check.
- **The local build needs scala-cli for the browser part**; the JVM tests and training need only Java and the Scala 3 release from GitHub (my workspace couldn't reach Maven Central, so the Scala.js build runs in GitHub Actions).

## How it's built

```
core/commons/          the simulation and the AI in plain Scala 3 (no libraries); runs on the JVM and in Scala.js
├── World.scala        the lake, the costs, the five kinds of rule, one season
├── Agents.scala       Q-learning fishers, the myopic and one-boat baselines, the trainer, scoring on many lakes
├── Experiment.scala   the rule finder: train, validate, choose, test; the cross-platform fingerprint
├── AppCore.scala      what the page calls: train, fish a lake, play as fisher 1, compare (JSON out)
└── Rng.scala          Mulberry32 random numbers, platform-independent number formatting, a tiny JSON writer
js/Api.scala           the Scala.js export (`Commons`) for the page
train/Train.scala      runs the whole experiment; writes reports/results.json and RESULTS.md
tests/Tests.scala      15 tests (random stream, formatting, JSON, lake growth, quota cap, taxes and fines move money only,
                       inspections, closures, same luck for every rule, Q-update, learners beat a collapse, fingerprint, app API)
web/                   page, styles, PWA manifest, service worker, icons
scripts/               scala.sh (compile and run with the GitHub release of Scala 3), test.sh, build, browser check, results check, icons
```

**CI.** GitHub Actions ([`tragedy-commons.yml`](../.github/workflows/tragedy-commons.yml)) runs the tests on the JVM and in Scala.js on Node, re-trains everything and checks the results match, compiles the Scala to JavaScript, opens the site in Chromium (trains fishers twice, fishes a lake, plays three seasons as fisher 1, checks the results and the JVM/browser fingerprint), deploys to Hugging Face, checks the live Space, and builds the Android APK with Capacitor.

## Tech

**Scala 3 (no libraries) · Scala.js · scala-cli · Q-learning (multi-agent, independent learners) · agent-based model · game theory (tragedy of the commons) · mechanism design · held-out evaluation · PWA · Capacitor (Android) · Playwright · GitHub Actions · Hugging Face Spaces**

**In one sentence, for interviews:** I built an agent-based fishery in plain Scala, compiled to the browser with Scala.js, where five independent Q-learning fishers share a lake and a rule finder tests 23 rule settings on validation lakes: with no rules the learners empty 37% of held-out lakes, and the chosen 20% catch quota stops every collapse and earns 3.4 times the money.
