---
title: JobPilot Job Tracker
emoji: 🧭
colorFrom: blue
colorTo: indigo
sdk: gradio
sdk_version: 6.33.0
python_version: "3.12"
app_file: app.py
pinned: false
license: mit
short_description: Job application tracker with an ML.NET assistant
models:
  - imraghava/jobpilot-job-family-model
tags:
  - ml-net
  - csharp
  - job-search
  - text-classification
  - onet
---

# 🧭 JobPilot: a job application tracker with an ML.NET assistant

Track every job you apply to on one board: **Saved → Applied → Interview → Offer / Rejected**.
Paste a job posting and JobPilot's **ML.NET** model tells you:

- the **job family** (one of 22, from Healthcare Support to Construction),
- the closest **official occupation** from the U.S. Department of Labor's O*NET database, with a link to its pay and job outlook, and how much preparation it usually needs,
- the **pay, work mode, job type, years of experience and seniority** written in the posting,
- the **skills** it asks for, and how well **your resume** matches, with the skills you're missing.

It also reminds you to **follow up** on applications that have gone quiet for 7 days, and suggests the skills that would unlock the most of your saved jobs.

🔒 **Private by design:** your jobs and resume are saved only in your own browser. Postings are sent to
the server just for analysis and are never stored. Use **Export** to keep a backup.

*Tip: for a full-size page, open the tracker in its own tab: [imraghava-job-tracker.hf.space/tracker/](https://imraghava-job-tracker.hf.space/tracker/).*

## How this Space works

The main app is C# (ASP.NET Core + ML.NET). This Space serves **the same tracker page** from Python, and
answers `/api/analyze` with a small self-contained .NET program that loads **the same trained ML.NET model**
and the same rules. A test in CI checks that this Space returns exactly what the C# app returns for
47 job postings before every deploy. The "Quick analyzer" section shows the raw result.

## Results

On 47 hand-written job postings across all 22 families, JobPilot gets the **right job family for 46**,
the **exact O*NET occupation for 41**, and reads the **pay in all 18** that state it, in 3.4 ms per posting.
On 10,242 held-out O*NET titles: 82.0% right family, 95.3% in the top 3.

Source, results and a demo video: [github.com/imraghava/ml-projects/tree/main/11-job-tracker](https://github.com/imraghava/ml-projects/tree/main/11-job-tracker)

Occupation data: O*NET 31.0 Database by the U.S. Department of Labor, Employment and Training Administration
(USDOL/ETA), used under the CC BY 4.0 license. O*NET® is a trademark of USDOL/ETA.
