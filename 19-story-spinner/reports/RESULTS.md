# Story Spinner: results

Written by `train/train.rb`; every number below comes from that run.

## Data

each book cut into 20 runs: runs 5 and 15 dev, 9 and 19 test, the rest training. Shared vocabulary: 16891 words (seen at least twice in training).

| Style | Books | Train tokens | Dev tokens | Test tokens |
|---|---|---|---|---|
| Fairy tales | Sara Cone Bryant and Thornton W. Burgess | 59467 | 7367 | 7446 |
| Lewis Carroll | Alice's Adventures in Wonderland | 27527 | 3462 | 3437 |
| Jane Austen | Emma, Persuasion, Sense and Sensibility | 349711 | 43698 | 43447 |
| G. K. Chesterton | The Ball and the Cross, The Innocence of Father Brown, The Man Who Was Thursday | 203617 | 25678 | 25045 |
| Herman Melville | Moby Dick | 204149 | 25557 | 25398 |

## Choosing the model (dev set only)

Budget: 8 MB for all five models. Mean dev perplexity over the five styles (lower is better).

| Order | Prune counts below | Mean dev perplexity | Size (MB) | Fits |
|---|---|---|---|---|
| 2 | 1 | 155.52 | 2.34 | yes |
| 3 | 1 | 140.33 | 10.39 | no |
| 3 | 2 | 143.08 | 3.31 | yes |
| 3 | 3 | 146.52 | 2.75 | yes |
| 4 | 1 | 139.2 | 25.45 | no |
| 4 | 2 | 142.71 | 3.78 | yes |
| 4 | 3 | 147.23 | 2.85 | yes |
| 5 | 1 | 139.09 | 45.17 | no |
| 5 | 2 | 142.77 | 3.95 | yes |
| 5 | 3 | 147.62 | 2.86 | yes |

Chosen: order 4, pruning counts below 2 at orders 3 and up.

## Test perplexity (scored once)

| Style | Unigram (add-one) | Bigram (add-one) | **Kneser-Ney, chosen** | Unpruned order 5 (reference) | Unknown words |
|---|---|---|---|---|---|
| Fairy tales | 497.8 | 2855.0 | **144.8** | 137.9 | 2.82% |
| Lewis Carroll | 469.7 | 3165.6 | **118.3** | 114.7 | 1.8% |
| Jane Austen | 449.2 | 1206.4 | **114.1** | 111.0 | 1.18% |
| G. K. Chesterton | 524.0 | 1948.3 | **182.7** | 179.6 | 4.89% |
| Herman Melville | 532.2 | 2230.8 | **220.9** | 217.7 | 4.68% |
| **Mean** | 494.6 | 2281.2 | **156.2** | 152.2 | |

## Who wrote this? (test passages)

| Passage length | Passages | **Kneser-Ney** | Unigram (bag of words) | Chance |
|---|---|---|---|---|
| 100 tokens | 1035 | **92.2%** | 90.6% | 20.0% |
| 25 tokens | 4181 | **82.8%** | 80.2% | 20.0% |

Accuracy is the mean over the five styles (each style counts the same).

| Style | Passages (100 tokens) | Kneser-Ney | Unigram |
|---|---|---|---|
| Fairy tales | 72 | 76.4% | 72.2% |
| Lewis Carroll | 33 | 97.0% | 93.9% |
| Jane Austen | 431 | 100.0% | 99.5% |
| G. K. Chesterton | 246 | 88.2% | 88.2% |
| Herman Melville | 253 | 99.6% | 99.2% |

## Does it copy the books?

40 stories of 80 tokens per style. Share of 8-token runs found word for word in that style's training text.

| Style | Stories, temperature 0.8 | Stories, temperature 1.0 | Held-out book text | Seconds per story (native Ruby) |
|---|---|---|---|---|
| Fairy tales | 3.0% | 0.4% | 1.0% | 0.032 |
| Lewis Carroll | 1.6% | 0.5% | 0.4% | 0.025 |
| Jane Austen | 0.8% | 0.2% | 0.1% | 0.033 |
| G. K. Chesterton | 1.1% | 0.8% | 0.2% | 0.029 |
| Herman Melville | 0.2% | 0.1% | 0.0% | 0.027 |
| **Mean** | 1.3% | 0.4% | 0.3% | |

## Example stories (seed 1, temperature 0.8)

**Fairy tales:** Once upon a time there was a little boy, and he had to do was to his feet, and they were, but perhaps he felt sure and the little Red Man!" said the tailor. / Then he thought made up, to see the Emperor, and the little Gingerbread Boy, and the old white garraun.

**Lewis Carroll:** Alice was beginning to the Dormouse,' said the Caterpillar. / 'You don't know.' / 'I wonder as she spoke (It was the White Rabbit, and on it.' / 'I think she felt that!' / Alice did not quite a good deal frightened tone,' said the Gryphon.

**Jane Austen:** It was a truth. The idea of the house, and a little of their being now, if I could be so, at least, by Mr. Knightley, the same; I do not know who were to meet--in the way of his manners towards the others.

**G. K. Chesterton:** Father Brown, and the two men in the old days of the table, the man with the false nose, I heard the old anarchist to the police. I am going, and they are all right. But that's why I saw the black head. "I am sure," he said," that we are all, he had never heard of our society rather than the whole, and had been to do so far more, and to a figure of the

**Herman Melville:** Call me. I have been a whale; and in the ship. / At last the other end, and for several times, is my own. / Nor, in those days in the middle of the room together. / In the first place, you would have been a whale; and that done, in the very beginning of the same in a dead, though, and for the time to take that all; but no, the boats, sir.

