# 11 · JobPilot: a job application tracker with an ML.NET assistant

**Track every job you apply to on one board. Paste a job posting and an ML.NET model, trained on the U.S. Department of Labor's O\*NET occupation data, tells you what kind of job it is, the matching official occupation, the pay, the skills it asks for, and how well your resume fits. Your jobs never leave your browser.**

![JobPilot demo](demo/demo.gif)

**🤗 [Try it live on Hugging Face](https://huggingface.co/spaces/imraghava/job-tracker)** (or [full page](https://imraghava-job-tracker.hf.space/tracker/)) · [Watch the demo video (1:52)](demo/demo.mp4), recorded automatically by GitHub Actions · [The model on Hugging Face](https://huggingface.co/imraghava/jobpilot-job-family-model)

## In plain English

1. **Add a job.** Type the title and company, and paste the posting.
2. **Press "Analyze with ML.NET".** In a few milliseconds JobPilot fills in:
   - the **job family**, one of 22, such as *Healthcare Support* or *Construction and Extraction*, with how sure the model is,
   - the closest **official occupation**, with a link to its O\*NET page for typical pay and job outlook, and how much preparation it usually needs,
   - the **pay** (and a yearly estimate for hourly pay), **remote / hybrid / on-site**, **full-time / part-time / contract**, **years of experience** and **seniority**,
   - the **skills, tools and licenses** it asks for: works for nurses, electricians, drivers and teachers as well as software engineers.
3. **Paste your resume once.** Every job shows a **match score** and the skills you're missing, and the board suggests which skill would help with the most of your jobs.
4. **Drag cards** as things move: Saved → Applied → Interview → Offer / Rejected. JobPilot counts your interview rate and flags applications that have been **quiet for 7 days** so you remember to follow up.
5. **Export** a backup file any time, and **Import** it on another computer.

No sign-up. Your jobs and resume are stored only in your own browser; postings are sent to the server just to be analyzed, and nothing is saved there.

## Try it yourself (5 minutes)

You need the free [.NET 10 SDK](https://dotnet.microsoft.com/download).

```bash
git clone https://github.com/imraghava/ml-projects.git
cd ml-projects/11-job-tracker
dotnet run --project src/JobPilot.Web
```

Open **http://localhost:5000** and press **Try 3 example jobs**, or **+ Add job** and paste a real posting. The first run trains the model from `data/training.csv` (about 3 minutes), then saves it.

Try the analyzer on its own:

```bash
curl -X POST localhost:5000/api/analyze -H "content-type: application/json" \
  -d '{"title":"Certified Nursing Assistant","posting":"Take vital signs. CNA certification and CPR required. $18-$21/hour."}'
# {"family":{"code":"31","name":"Healthcare Support","confidence":0.67,...},
#  "occupation":{"code":"31-1131.00","title":"Nursing Assistants",...,"preparation":{"name":"Job Zone Three: Medium Preparation Needed",...}},
#  "salary":{"min":18,"max":21,"period":"hour","annualMin":37440,...},"skills":["Vital signs","BLS/CPR","CNA certification"],...}
```

Tests and retraining:

```bash
dotnet test JobPilot.slnx                       # 50 xUnit tests: rules, skills, model, occupation lookup, API
dotnet run --project src/JobPilot.Trainer       # trains, measures, saves the model + reports/
python data/prepare_data.py                     # rebuilds data/ from the O*NET 31.0 database
```

## How it works

```mermaid
flowchart LR
    A[Tracker page<br/>board kept in the browser] -- POST /api/analyze --> B[JobAnalyzer]
    B --> C[ML.NET model<br/>job family, 22 classes]
    C --> D[O*NET lookup<br/>closest occupation,<br/>preparation level]
    B --> E[Rules<br/>pay, work mode, type,<br/>experience, seniority]
    B --> F[Skills list<br/>134 skills, tools, licenses]
    F --> G[Resume match<br/>score + missing skills]
```

| Part | What it does | How |
|---|---|---|
| **Job family** | Which of 22 families the job belongs to | ML.NET `FeaturizeText` (words, word pairs, 4-letter pieces) + `LbfgsMaximumEntropy`, trained on 71,000 O\*NET titles, tasks and descriptions. The title counts 70% and the posting text 30%. |
| **Closest occupation** | Which of O\*NET's 997 occupations it is, with a link and the usual preparation | TF-IDF similarity between the title and O\*NET's 59,000 job titles. When a title belongs to several occupations ("Line Cook"), the posting is compared with each one's official task list to break the tie. |
| **Practical facts** | Pay, remote/hybrid/on-site, job type, years, seniority | Regular expressions: these are written in a handful of predictable ways. "$2M budget" is correctly not read as pay. |
| **Skills and resume match** | Skills in the posting; which ones your resume has | A hand-curated list of 134 skills across many kinds of work, with aliases ("k8s" = Kubernetes). Longer names win, so "AWS certification" (welding) isn't read as AWS (cloud). |

## Results

Measured by GitHub Actions on data the model never trained on. Full details, including every test posting, in [`reports/RESULTS.md`](reports/RESULTS.md).

| Test | Items | Right job family | Right family in the top 3 |
|---|---:|---:|---:|
| Held-out O\*NET job titles | 10,242 | 82.0% | 95.3% |
| Held-out O\*NET task statements | 3,957 | 61.9% | 85.3% |
| **Hand-written job postings** ([`data/postings_probe.csv`](data/postings_probe.csv)) | 47 | **97.9%** | |

On the 47 hand-written postings, which span all 22 families from CNC machinist to clinical psychologist:

- **46 of 47** get the right job family, and **41 of 47** the exact O\*NET occupation.
- **Pay is read correctly in all 18** postings that state it.
- One posting takes **3.4 ms** to analyze.

**What the model reads:** on the postings, the title alone gets 97.9% of families right and the posting text alone 78.7%. Titles carry most of the signal; the text still helps when a title is vague, like "Associate".

**Honest misses:**

- **"Account Executive"** (SaaS sales) was read as advertising: in O\*NET the same title belongs to advertising and promotions managers. It's a genuinely ambiguous title.
- **Same family, neighbouring occupation:** "Hair Stylist" → barbers, "Line Cook" → short-order cooks, "Warehouse Associate" → truck loaders, "Landscaping Crew Member" → crew supervisors.
- **"Substance Abuse Counselor"** matched 21-1011, an older O\*NET code for the same job, rather than 21-1018. Arguably right.

## Engineering notes

- **One page, two hosts, one model.** ASP.NET Core serves the tracker and `/api/analyze` locally. On Hugging Face, a Python host serves the same page and API, and a small self-contained .NET program ([`JobPilot.Scorer`](src/JobPilot.Scorer/Program.cs)) runs the same ML.NET model and rules. CI proves they match: the Python host must return exactly what the C# app returns for all 47 postings before anything is deployed.
- **Reproducible.** Training is single-threaded, so the same data always gives the same model and the same numbers.
- **Private.** Jobs and the resume live in `localStorage` (with a fallback when the browser blocks it); text is inserted with `textContent`, never as HTML.
- **Deploying to free ZeroGPU took three fixes, each found from the Space's logs:** turning off Gradio's server-side rendering (it took port 7860), making Gradio the root app, and wiring the placeholder `@spaces.GPU` function to a Gradio event.

## Project structure

```
11-job-tracker/
├── src/
│   ├── JobPilot.Core/          # ML.NET family model, O*NET occupation lookup, posting rules, skills, analyzer
│   ├── JobPilot.Web/           # ASP.NET Core: /api/analyze + the tracker page (wwwroot/)
│   ├── JobPilot.Trainer/       # trains, measures, writes reports/ and the parity reference
│   └── JobPilot.Scorer/        # bridge: the same model and rules over stdin/stdout, for Python
├── tests/JobPilot.Tests/       # 50 xUnit tests
├── hf-space/                   # the Hugging Face host (Python + Gradio) and its tests
├── data/                       # O*NET 31.0 extracts, 134 skills, 47 hand-written test postings, prepare_data.py
├── reports/                    # RESULTS.md + metrics.json, written by the trainer in CI
└── demo/                       # Playwright recording script, video script, demo.mp4 / demo.gif
```

## Tech

**C# · .NET 10 · ASP.NET Core · ML.NET 6 (FeaturizeText, L-BFGS multiclass logistic regression) · TF-IDF search · xUnit · HTML/CSS/JavaScript · Python · FastAPI · Gradio · Hugging Face Spaces · GitHub Actions · Playwright**

**In one sentence, for interviews:** I built a free job application tracker in ASP.NET Core with an ML.NET model trained on 71,000 rows of U.S. Department of Labor O\*NET data that classifies postings into 22 job families (46 of 47 hand-written postings right), matches the exact occupation by TF-IDF search, extracts pay and skills, and scores resume fit. The same model runs on Hugging Face through a C# scorer, with CI parity tests.

## Data and licence

Occupation data: **O\*NET 31.0 Database** by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), used under the [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) license. Raghava Mahankali has modified all or some of this information. USDOL/ETA has not approved, endorsed, or tested these modifications. O\*NET® is a trademark of USDOL/ETA. The skills list and test postings were written for this project.
