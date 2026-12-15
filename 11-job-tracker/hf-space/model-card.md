---
license: mit
library_name: ml-net
pipeline_tag: text-classification
language:
  - en
tags:
  - ml-net
  - csharp
  - job-search
  - onet
  - occupation-classification
---

# JobPilot job family model (ML.NET)

Reads a job title and/or job posting and predicts which of the **22 occupation families** (SOC 2018
major groups, e.g. *Healthcare Support*, *Construction and Extraction*, *Computer and Mathematical*)
the job belongs to. It powers [JobPilot](https://huggingface.co/spaces/imraghava/job-tracker), a free
job application tracker.

## Files

| File | What it is |
|---|---|
| `job-family.zip` | The ML.NET model: load with `mlContext.Model.Load` |
| `metrics.json`, `RESULTS.md` | Full evaluation, including every hand-written test posting |

## Use it from C#

```csharp
var model = FamilyModel.Load("job-family.zip");          // JobPilot.Core, in the source repository
var families = model.Predict("Registered Nurse", posting); // title counts 70%, posting text 30%
```

## Model

ML.NET `FeaturizeText` (words, word pairs and 4-character pieces) followed by `LbfgsMaximumEntropy`
(multiclass logistic regression), with families weighted equally. Single-threaded, so training is reproducible.

## Training data

About 78,000 rows from the **O*NET 31.0 Database**: 59,000 job titles (official, alternate and
reported by workers), 18,800 task statements and 997 occupation descriptions. Titles that O*NET lists
under two different families are left out.

O*NET 31.0 Database by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA),
used under the CC BY 4.0 license. Raghava Mahankali has modified all or some of this information.
USDOL/ETA has not approved, endorsed, or tested these modifications. O*NET® is a trademark of USDOL/ETA.

## Results

| Test | Items | Right family | Right family in top 3 |
|---|---:|---:|---:|
| Held-out O*NET job titles | 10,242 | 82.0% | 95.3% |
| Held-out O*NET task statements | 3,957 | 61.9% | 85.3% |
| Hand-written job postings (title 70% + text 30%) | 47 | 97.9% | |

On the postings, the title alone scores 97.9% and the posting text alone 78.7%. See `RESULTS.md` for every posting.

## Limitations

Ambiguous titles: "Account Executive" in SaaS sales is read as advertising, because O*NET lists that title there. Titles carry most of the
signal; a vague title ("Associate") with little posting text is the hardest case. U.S. occupations and
English only.

Source: [github.com/imraghava/ml-projects/tree/main/11-job-tracker](https://github.com/imraghava/ml-projects/tree/main/11-job-tracker)
