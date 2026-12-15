# Trust Arena: results

All numbers come from `npm run experiments` (seeded, so they repeat exactly).

## Tournament: every strategy plays every other for 200 rounds (10 repeats)

| Rank | No mistakes | Points/round | 5% of moves are mistakes | Points/round |
|---:|---|---:|---|---:|
| 1 | 🧊 Grudger | 2.56 | 😈 Always Betray | 2.16 |
| 2 | 🪞 Tit for Tat | 2.47 | 🤖 AI (Q-learning) | 2.16 |
| 3 | 🐢 Tit for Two Tats | 2.43 | 🧊 Grudger | 2.14 |
| 4 | 🤝 Generous Tit for Tat | 2.37 | 🪞 Tit for Tat | 2.11 |
| 5 | 🔁 Win-Stay, Lose-Shift | 2.36 | 🐢 Tit for Two Tats | 2.09 |
| 6 | 😇 Always Trust | 2.18 | 🔁 Win-Stay, Lose-Shift | 2.09 |
| 7 | 😈 Always Betray | 2.06 | 🎲 Coin Flip | 2.07 |
| 8 | 🤖 AI (Q-learning) | 2.04 | 🤝 Generous Tit for Tat | 2.05 |
| 9 | 🎲 Coin Flip | 2.03 | 😇 Always Trust | 1.74 |

## Evolution: shares of the population after 200 generations

| No mistakes | Share | 5% mistakes | Share |
|---|---:|---|---:|
| Grudger | 23.1% | Generous Tit for Tat | 74.0% |
| Tit for Tat | 18.9% | Tit for Two Tats | 20.9% |
| Tit for Two Tats | 17.2% | Tit for Tat | 4.5% |
| Generous Tit for Tat | 15.4% | Coin Flip | 0.6% |
| Win-Stay, Lose-Shift | 15.2% | Win-Stay, Lose-Shift | 0.0% |

## What the AI learns against each opponent (3,000 practice games of 30 rounds)

| Opponent | Learned to open with | After mutual trust (C,C) | After being betrayed (C,D) | Points/round at start → end of training |
|---|---|---|---|---|
| 🪞 Tit for Tat | trust | trust | trust | 2.42 → 2.98 |
| 🤝 Generous Tit for Tat | trust | betray | betray | 2.84 → 3.03 |
| 🐢 Tit for Two Tats | betray | betray | betray | 3.37 → 3.96 |
| 🔁 Win-Stay, Lose-Shift | trust | betray | betray | 2.82 → 3.02 |
| 🧊 Grudger | trust | trust | betray | 0.95 → 2.77 |
| 😇 Always Trust | betray | betray | (never happens) | 4.42 → 4.97 |
| 😈 Always Betray | betray | (never happens) | betray | 0.83 → 0.99 |
| 🎲 Coin Flip | betray | betray | betray | 2.55 → 2.96 |

## Strategy detector: 10 rounds of play, every strategy against every opponent (320 games)

- Named exactly right: **50.0%**
- Right answer tied for most likely: **98.4%**
- Ties are honest: against an opponent who always trusts, Tit for Tat, Grudger and Always Trust make identical moves, so no method can tell them apart.
