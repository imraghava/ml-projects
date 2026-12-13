---
license: mit
library_name: ml-net
pipeline_tag: text-classification
language:
  - en
tags:
  - ml-net
  - csharp
  - content-moderation
  - spam-detection
  - toxicity
---

# Stranger Chat message-safety model (ML.NET)

Classifies a short chat message as **Safe**, **Abusive** or **Spam**. It powers
[Stranger Chat](https://huggingface.co/spaces/imraghava/stranger-chat), where any message that is
at least {THRESHOLD} likely to be Abusive or Spam is blocked before the other person sees it.

## Files

| File | What it is |
|---|---|
| `message-safety.zip` | The ML.NET model (load with `mlContext.Model.Load`) |
| `message-safety.json` | The block threshold chosen on a validation set |
| `metrics.json`, `RESULTS.md` | Full evaluation |

## Use it from C#

Text must be cleaned exactly as in training (emoji, links, emails and phone numbers removed). The
`SafetyFilter` class in the source repository does this for you:

```csharp
var filter = SafetyFilter.Load("message-safety.zip");   // reads message-safety.json too
var verdict = filter.Check("shut up you stupid idiot");  // Allowed = false, Label = "Abusive"
```

## Model

ML.NET `FeaturizeText` (words, word pairs, 4-character pieces) followed by `LbfgsMaximumEntropy`
(multiclass logistic regression) with labels balanced by weight. It was chosen over SDCA on a
validation set (balanced recall 88.5% vs 65.8%). Training is single-threaded, so it is reproducible.

## Training data

52,091 messages from Jigsaw/Wikipedia comments (CC0 labels, CC BY-SA text), tweets labelled for
offensive language (MIT), Topical-Chat (CDLA-Sharing 1.0), and the SMS and YouTube spam collections
(CC BY 4.0). See [data/LICENSES.md](https://github.com/imraghava/ml-projects/blob/main/10-stranger-chat/data/LICENSES.md).

## Results

| Test set | Correct label | Harmful blocked | Friendly blocked by mistake |
|---|---:|---:|---:|
| 10,418 held-out public messages | 93.2% | 83.6% | 1.9% |
| 95 hand-written chat messages | 86.3% | 73.3% | 0 of 50 |

## Limitations

- About half of modern scams (fake jobs, crypto, parcel fees) get through: the spam data is from 2011 to 2015.
- Threats and harassment without insulting words ("I'll find you and beat you up") can pass.
- Mild swearing ("damn") can be flagged, because the tweet data labels swearing as offensive.
- English only. Use it as one layer of moderation, alongside reporting and human review.

Source: [github.com/imraghava/ml-projects/tree/main/10-stranger-chat](https://github.com/imraghava/ml-projects/tree/main/10-stranger-chat)
