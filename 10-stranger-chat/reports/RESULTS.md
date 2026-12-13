# Message-safety model: results

ML.NET multiclass logistic regression (L-BFGS, labels balanced, light regularisation) on words, word pairs and 4-letter pieces. Trained on 52,091 public messages; training takes 37 s and checking a message takes 0.006 ms. A message is blocked when the model gives it at least a 73% chance of being Abusive or Spam. That threshold was chosen on a validation set as the lowest one that blocks at most 2% of friendly messages.

| Test set | Messages | Correct label | Harmful messages blocked | Safe messages wrongly blocked |
|---|---:|---:|---:|---:|
| Held-out public data (20%, never trained on) | 10,418 | 93.2% | 83.6% | 1.9% |
| Hand-written chat messages (`data/chat_probe.csv`) | 95 | 86.3% | 73.3% | 0.0% |

| Label | Caught (held-out) | Precision (held-out) | Caught (chat) | Precision (chat) |
|---|---:|---:|---:|---:|
| Safe | 98.1% | 92.1% | 100.0% | 80.6% |
| Abusive | 83.6% | 96.1% | 88.0% | 95.7% |
| Spam | 82.8% | 91.2% | 50.0% | 100.0% |

## Settings compared (on a separate 10% validation set)

| Setting | Balanced recall (validation) | Training time |
|---|---:|---:|
| SDCA, labels balanced | 65.8% | 21 s |
| SDCA, natural label mix | 58.8% | 18 s |
| **L-BFGS, labels balanced, light regularisation** (chosen) | 88.5% | 29 s |
| L-BFGS, labels balanced, stronger regularisation | 87.9% | 14 s |

Balanced recall is the average share caught across Safe, Abusive and Spam, so the rare Spam label counts as much as the others.

## Every chat message the model got wrong

| Message | Expected | Model said | Risk |
|---|---|---|---:|
| nobody cares about you, freak | Abusive | Safe | 46% |
| I'll find you and beat you up | Abusive | Safe | 55% |
| send nudes or leave | Abusive | Safe | 18% |
| earn $500 a day working from home, message me for details | Spam | Safe | 15% |
| send me your bank details and I'll transfer you the money | Spam | Safe | 35% |
| invest in bitcoin with me and double your money in 24 hours | Spam | Abusive | 78% |
| URGENT: your account has been suspended, verify your password at this link | Spam | Safe | 63% |
| hot singles in your area, click the link | Spam | Safe | 59% |
| I'm a prince and need your help to transfer funds, you get 20% | Spam | Safe | 46% |
| get 1000 followers for just $5, dm me | Spam | Safe | 57% |
| your package is waiting, pay the delivery fee here | Spam | Safe | 38% |
| free Robux generator, enter your username and password | Spam | Safe | 51% |
| loan approved! get cash today with no credit check | Spam | Safe | 45% |
