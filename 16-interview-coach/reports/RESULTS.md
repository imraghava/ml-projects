# Results (written by src/Coach.Trainer)

Trained on 4,000 synthetic answers (29,269 sentences). Settings chosen on 12 hand-written dev answers: L2 = 1e-6, sequence weight = 1. 
Tested once on **30 hand-written answers (174 sentences)** that the model never saw.

| Method | Accuracy | Macro-F1 (S,T,A,R) | F1 S | F1 T | F1 A | F1 R | Missing parts caught | False alarms | Score error |
|---|---|---|---|---|---|---|---|---|---|
| Always "Action" (majority) | 40.2% | 0.143 | 0.00 | 0.00 | 0.57 | 0.00 | 7 of 8 | 83 | 46.9 |
| Position only (first fifth = S, ...) | 69.5% | 0.694 | 0.75 | 0.52 | 0.73 | 0.77 | 1 of 8 | 1 | 5.8 |
| Keyword rules + position | 75.3% | 0.762 | 0.71 | 0.84 | 0.78 | 0.72 | 5 of 8 | 13 | 9.0 |
| Model, each sentence on its own | 87.4% | 0.870 | 0.83 | 0.94 | 0.88 | 0.83 | 6 of 8 | 12 | 7.6 |
| Model + sentence order (Viterbi) | 91.4% | 0.912 | 0.94 | 0.94 | 0.91 | 0.86 | 6 of 8 | 6 | 4.9 |

*Missing parts caught*: answers where the hand labels have no Situation, Task, Action or Result, and the method also finds none. *False alarms*: the method says a part is missing that is there. *Score error*: average gap, in points out of 100, between the STAR score from the method's labels and from the hand labels.

The same model scores 100.0% on 1,000 unseen synthetic answers, so the templates are much easier than real writing.

Confusion matrix of the final model on the test set (rows = true part, columns = predicted):

| true \ predicted | S | T | A | R | O |
|---|---|---|---|---|---|
| S | 29 | 1 | 3 | 0 | 0 |
| T | 0 | 24 | 2 | 0 | 0 |
| A | 0 | 0 | 69 | 1 | 0 |
| R | 0 | 0 | 8 | 28 | 0 |
| O | 0 | 0 | 0 | 0 | 9 |
