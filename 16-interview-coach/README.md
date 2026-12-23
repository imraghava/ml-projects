# 16 · Interview Answer Coach (C# + Blazor WebAssembly + a STAR sentence classifier)

**Paste a behavioural interview answer and see every sentence labelled as Situation, Task, Action or Result, a STAR score out of 100, and tips to make it stronger. The model is a softmax regression with Viterbi decoding, written and trained from scratch in C#. The same C# runs in your browser with Blazor WebAssembly and installs on your phone.**

![Interview Answer Coach demo](demo/demo.gif)

**🎤 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/interview-coach)** · [Watch the demo video](demo/demo.mp4) · [Android app (APK)](https://github.com/imraghava/ml-projects/releases/tag/interview-coach-v1)

## The idea in plain English

"Tell me about a time you..." questions are where many interviews are won or lost. Interviewers listen for the **STAR** shape: the **Situation**, your **Task**, the **Actions** you took, and the **Result**. Most weak answers have the same few problems: a long story with no result, a lot of "we" and very little "I", or two minutes of background and one sentence about what you actually did.

The coach reads your answer one sentence at a time and decides which STAR part each sentence is. Then it checks the shape: is every part there, are the actions the biggest part, does the result have a number, do you say "I", is it in order, is it a sensible length? Each check gives points and, if it fails, a tip.

## Try it yourself

**No install:** open [huggingface.co/spaces/imraghava/interview-coach](https://huggingface.co/spaces/imraghava/interview-coach). Pick an example (a strong answer, one with no result, one that says "we" all the time, one with a long background) or press **Write my own**. The score updates as you type, and nothing you type leaves your browser.

**On your phone:** open the same link and choose **Add to Home Screen** (iPhone: Share → Add to Home Screen; Android: ⋮ → Install app). It works offline. On Android you can also install the [APK from the release](https://github.com/imraghava/ml-projects/releases/tag/interview-coach-v1).

**On your computer** (.NET 8 SDK):

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/16-interview-coach
scripts/test.sh                 # builds the C# coach and runs the 11 tests (works offline: no NuGet packages)
scripts/test.sh --train         # re-trains first (rewrites reports/ and the shipped model)
dotnet run --project src/Coach.Web    # the Blazor app at http://localhost:5000 (needs NuGet for Blazor)
```

## The ML part

**Data.** There is no public dataset of interview answers labelled by STAR part, so:

- **Training: 4,000 synthetic answers** (29,269 sentences) from [`Generator.cs`](src/Coach.Core/Generator.cs): sentence templates for each part, filled from 25 made-up workplaces (a nurse, a store manager, a data analyst, a warehouse supervisor...). Some leave a part out (18% have no Task, 16% no Result), so the model sees incomplete answers too. **These are synthetic: I wrote the templates.**
- **Choosing settings: 12 hand-written answers** ([`data/dev_answers.txt`](data/dev_answers.txt), 61 sentences).
- **Test: 30 hand-written answers** ([`data/test_answers.txt`](data/test_answers.txt), 174 sentences) in a natural spoken style, across many different jobs, 8 of them deliberately missing a part. I wrote and labelled them before the model or the generator existed. A test checks that no hand-written sentence (of 4+ words) appears in the training data.

**Model** ([`Model.cs`](src/Coach.Core/Model.cs)):
1. **Features** for each sentence ([`Features.cs`](src/Coach.Core/Features.cs)): its words and word pairs, its first one to three words ("My job was...", "As a result..."), where it sits in the answer (5 position buckets, first, last), and cues such as a number, "I" or "we", and a past-tense verb. 5,084 features survive the minimum count.
2. **Softmax (multinomial logistic) regression**, from scratch: AdaGrad stochastic gradient descent with an L2 penalty, 6 passes over the data.
3. **Viterbi decoding** with learned part-to-part transition scores (Situation usually comes before Task, Results come last), so one odd sentence can't break the order of a whole answer.

The L2 penalty (1e-6) and the weight of the order model (1.0) were chosen on the 12 dev answers only. The test answers were scored once, at the end.

**Baselines.** Calling everything an Action (the most common part); labelling by position only (first fifth Situation, then Task, the middle Action, the last quarter Result); and a set of hand-written keyword rules ("my job", "as a result", numbers...) that fall back to position.

## Results

From [`reports/RESULTS.md`](reports/RESULTS.md), on the 30 hand-written test answers (174 sentences):

| Method | Sentences right | Macro-F1 (S,T,A,R) | Missing parts caught | False alarms | Score error |
|---|---|---|---|---|---|
| Always "Action" | 40.2% | 0.143 | 7 of 8 | 83 | 46.9 |
| Position only | 69.5% | 0.694 | 1 of 8 | 1 | 5.8 |
| Keyword rules + position | 75.3% | 0.762 | 5 of 8 | 13 | 9.0 |
| Model, each sentence on its own | 87.4% | 0.870 | 6 of 8 | 12 | 7.6 |
| **Model + sentence order (Viterbi)** | **91.4%** | **0.912** | **6 of 8** | **6** | **4.9** |

- *Missing parts caught*: of the 8 times a test answer has no Situation, Task, Action or Result, how often the method also finds that part missing. *False alarms*: how often it says a part is missing when it is there. *Score error*: the average gap, in points out of 100, between the STAR score from the method's labels and the score from my hand labels.
- The order model helps most with Situations (F1 0.83 → 0.94) and halves the false alarms (12 → 6).
- The most common mistake: **8 of the 36 Results were labelled as Actions**, mostly results told as events rather than with the usual words, such as "The crashes stopped within an hour and we didn't lose the rest of the sale.".
- On 1,000 unseen **synthetic** answers the model gets **100.0%**. That is a warning, not a boast: the templates are far easier than real writing, which is why the honest number is the hand-written one.

## Honest limitations

- **The training answers are synthetic and the test answers are mine.** I wrote both, in English, in a fairly plain style. Answers written by other people, with long run-on sentences or a different structure, will likely do worse than 91%. The test set is small (174 sentences), so the numbers could move by a few points with different answers.
- **The dev set is tiny** (61 sentences), so the chosen settings are noisy; several settings scored within a few points of each other.
- **Sentence level only.** A sentence that holds both an action and its result ("I rolled back the change and the site came back") gets one label.
- **The score is my rubric**, a simple checklist (15/10/20/20 points for the four parts, then actions share, a number in the result, "I" vs "we", order and length). It isn't validated against real interview outcomes, and a perfect structure doesn't make a good story.
- It doesn't judge whether what you did was impressive, true or relevant to the question.

## How it's built

```
src/Coach.Core/        the coach, no NuGet packages (builds offline, runs on the server, in tests and in the browser)
├── Text.cs              sentence splitter and tokenizer
├── Features.cs          what the model sees for one sentence
├── Model.cs             softmax regression (AdaGrad + L2), transition scores, Viterbi, save/load
├── Coach.cs             the STAR score, checks and tips
├── Baselines.cs         majority, position and keyword baselines; accuracy and F1
├── Generator.cs         the synthetic training answers
└── Resources/model.txt  the trained weights, embedded in the library
src/Coach.Trainer/     chooses settings on dev, trains, scores the test set once, writes reports/
src/Coach.Web/         Blazor WebAssembly page (App.razor), PWA manifest, offline service worker, icons
tests/Coach.Tests/     11 tests with a tiny runner (no test framework, so they run offline too)
data/                  the hand-written dev and test answers
scripts/               offline test script, site builder, browser smoke test, results check, icon drawing
```

**C# in the browser.** Blazor WebAssembly downloads the .NET runtime (WebAssembly) and the app's own DLLs, then runs the same `Coach.Core` code that the tests and the trainer use. No server is involved after the page loads.

**CI.** GitHub Actions ([`interview-coach.yml`](../.github/workflows/interview-coach.yml)) runs the tests, re-trains from scratch and checks that the results and the model file come out identical, publishes the Blazor site, opens it in Chromium to check it works, deploys it to Hugging Face, checks the live Space, and builds the Android APK with Capacitor.

## Tech

**C# 12 · .NET 8 · Blazor WebAssembly · softmax regression (AdaGrad SGD, from scratch) · Viterbi decoding · synthetic data generation · PWA · Capacitor (Android) · Playwright · GitHub Actions · Hugging Face Spaces**

**In one sentence, for interviews:** I built an interview answer coach in C# that runs in the browser with Blazor WebAssembly, where a from-scratch softmax regression with Viterbi decoding labels each sentence as Situation, Task, Action or Result: 91.4% correct on 30 hand-written held-out answers vs 75.3% for keyword rules, trained only on synthetic answers.
