// Trains JobPilot's ML.NET job family model, measures it and saves it.
//
//   dotnet run --project src/JobPilot.Trainer
//
// 1. Holds back 20% of the O*NET rows (stratified by family) and trains on the other 80%.
// 2. Scores the held-back titles and task statements, and 47 hand-written job postings
//    (data/postings_probe.csv) that look like real ads: by title, by posting text, and both.
// 3. Checks the whole analyzer on those postings: family, exact O*NET occupation, speed.
// 4. Retrains on 100% of the rows, saves models/job-family.zip, and writes reports/ plus the
//    reference results the Python edition must reproduce.

using System.Diagnostics;
using System.Globalization;
using System.Text;
using System.Text.Json;
using JobPilot.Core;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

var paths = ProjectPaths.Find(Directory.GetCurrentDirectory());
var rows = FamilyModel.Usable(paths.LoadTraining());
var probe = paths.LoadProbe();
var families = paths.LoadFamilies();
Console.WriteLine($"Loaded {rows.Count:N0} O*NET rows in {rows.Select(r => r.Family).Distinct().Count()} families; {probe.Count} hand-written postings");

var rng = new Random(42);
var train = new List<TrainingRow>();
var test = new List<TrainingRow>();
foreach (var g in rows.GroupBy(r => r.Family))
{
    var shuffled = g.OrderBy(_ => rng.Next()).ToList();
    var n = (int)Math.Round(shuffled.Count * 0.2);
    test.AddRange(shuffled.Take(n));
    train.AddRange(shuffled.Skip(n));
}

var clock = Stopwatch.StartNew();
var (draft, draftSchema) = FamilyModel.Train(train);
var trainSeconds = clock.Elapsed.TotalSeconds;
Console.WriteLine($"Trained on {train.Count:N0} rows in {trainSeconds:F0} s");
var tmpModel = Path.Combine(Path.GetTempPath(), $"jobpilot-draft-{Guid.NewGuid():N}.zip");
FamilyModel.Save(draft, draftSchema, tmpModel);
var model = FamilyModel.Load(tmpModel);

string Top(Dictionary<string, float> p) => p.MaxBy(x => x.Value).Key;
bool InTop3(Dictionary<string, float> p, string family) => p.OrderByDescending(x => x.Value).Take(3).Any(x => x.Key == family);

var heldOut = new Dictionary<string, object>();
foreach (var kind in new[] { "title", "task" })
{
    var subset = test.Where(r => kind == "title" ? r.Kind is "title" or "occupation" : r.Kind is "task" or "description").ToList();
    var preds = subset.Select(r => model.Predict(r.Text)).ToList();
    heldOut[kind] = new
    {
        rows = subset.Count,
        accuracy = Math.Round(subset.Zip(preds).Count(x => Top(x.Second) == x.First.Family) / (double)subset.Count, 4),
        top3 = Math.Round(subset.Zip(preds).Count(x => InTop3(x.Second, x.First.Family)) / (double)subset.Count, 4),
    };
}

double ProbeAccuracy(Func<ProbePosting, Dictionary<string, float>> predict) =>
    Math.Round(probe.Count(p => Top(predict(p)) == p.Family) / (double)probe.Count, 4);

var probeTitle = ProbeAccuracy(p => model.Predict(p.Title));
var probePosting = ProbeAccuracy(p => model.Predict(p.Posting));
var probeBoth = ProbeAccuracy(p => model.Predict(p.Title, p.Posting));

var analyzer = new JobAnalyzer(model, paths);
var results = probe.Select(p => (Posting: p, Analysis: analyzer.Analyze(p.Title, p.Posting))).ToList();
bool OccupationOk(ProbePosting p, JobAnalysis a) =>
    a.Occupation is not null && p.Occupations.Split('|').Any(code => a.Occupation.Code.StartsWith(code, StringComparison.Ordinal));
var familyOk = results.Count(r => r.Analysis.Family?.Code == r.Posting.Family);
var occupationOk = results.Count(r => OccupationOk(r.Posting, r.Analysis));
var salaryFound = results.Count(r => r.Analysis.Salary is not null);
// Postings that state pay: a "$" amount that isn't a budget in millions or billions ("$2M budget").
var payPattern = new System.Text.RegularExpressions.Regex(@"\$\s?\d[\d,.]*\s?[kK]?(?![\d.,]|\s?(?:[MmBb]\b|million|billion))");
var withPay = probe.Count(p => payPattern.IsMatch(p.Posting));

foreach (var p in probe.Take(5)) analyzer.Analyze(p.Title, p.Posting);   // warm-up
clock.Restart();
const int reps = 5;
for (var i = 0; i < reps; i++) foreach (var p in probe) analyzer.Analyze(p.Title, p.Posting);
var msPerPosting = clock.Elapsed.TotalMilliseconds / (reps * probe.Count);

Console.WriteLine($"Held-out titles: {heldOut["title"]}");
Console.WriteLine($"Held-out tasks:  {heldOut["task"]}");
Console.WriteLine($"Hand-written postings: family by title {Pct(probeTitle)}, by posting {Pct(probePosting)}, both {Pct(probeBoth)}");
Console.WriteLine($"Analyzer on postings: family {familyOk}/{probe.Count}, exact occupation {occupationOk}/{probe.Count}, pay found {salaryFound}/{withPay}, {msPerPosting:F1} ms per posting");
foreach (var (p, a) in results.Where(r => r.Analysis.Family?.Code != r.Posting.Family || !OccupationOk(r.Posting, r.Analysis)))
    Console.WriteLine($"  {p.Title}: expected {p.Family} {p.Occupations}, got {a.Family?.Code} {a.Occupation?.Code} ({a.Occupation?.Title})");

// Final model on all the data.
clock.Restart();
var (finalModel, schema) = FamilyModel.Train(rows);
FamilyModel.Save(finalModel, schema, paths.Model);
File.Delete(tmpModel);
Console.WriteLine($"Final model trained in {clock.Elapsed.TotalSeconds:F0} s and saved ({new FileInfo(paths.Model).Length / 1e6:F1} MB) to {paths.Model}");

// Reference results for the Python edition's parity test.
const string SampleResume = "Software engineer with 6 years of C#, .NET, SQL Server and Azure experience. Built REST APIs, used Docker and Git, " +
    "led Agile/Scrum ceremonies and mentored junior developers. Also comfortable with Python and Excel. CPR certified. Spanish speaker.";
var final = new JobAnalyzer(FamilyModel.Load(paths.Model), paths);
var json = new JsonSerializerOptions(JsonSerializerDefaults.Web);
var reference = probe.Select((p, i) => new { title = p.Title, posting = p.Posting, resume = i % 2 == 0 ? SampleResume : "", analysis = final.Analyze(p.Title, p.Posting, i % 2 == 0 ? SampleResume : "") });
File.WriteAllText(Path.Combine(paths.Root, "models", "parity_reference.json"), JsonSerializer.Serialize(reference, json));

var reports = Directory.CreateDirectory(Path.Combine(paths.Root, "reports")).FullName;
var metrics = new
{
    data = new { rows = rows.Count, train = train.Count, test = test.Count, families = rows.Select(r => r.Family).Distinct().Count(), occupations = rows.Select(r => r.Code).Distinct().Count(), postings = probe.Count },
    train_seconds = Math.Round(trainSeconds, 1),
    ms_per_posting = Math.Round(msPerPosting, 2),
    held_out = heldOut,
    postings_family = new { by_title = probeTitle, by_posting = probePosting, both = probeBoth },
    postings_analyzer = new { family = familyOk, occupation = occupationOk, pay_found = salaryFound, with_pay = withPay, total = probe.Count },
    postings = results.Select(r => new
    {
        title = r.Posting.Title, expected_family = r.Posting.Family, expected_occupation = r.Posting.Occupations,
        family = r.Analysis.Family?.Code, confidence = Math.Round(r.Analysis.Family?.Confidence ?? 0, 3),
        occupation = r.Analysis.Occupation?.Code, occupation_title = r.Analysis.Occupation?.Title,
        preparation = r.Analysis.Occupation?.Preparation?.Zone, salary = r.Analysis.Salary?.Text, work_mode = r.Analysis.WorkMode,
        skills = r.Analysis.Skills,
    }),
};
File.WriteAllText(Path.Combine(reports, "metrics.json"), JsonSerializer.Serialize(metrics, new JsonSerializerOptions { WriteIndented = true }));

var md = new StringBuilder();
md.AppendLine("# JobPilot model: results");
md.AppendLine();
md.AppendLine($"ML.NET `FeaturizeText` + `LbfgsMaximumEntropy` trained on {train.Count:N0} O*NET 31.0 job titles, task statements and " +
              $"descriptions ({rows.Select(r => r.Code).Distinct().Count()} occupations, 22 families) in {trainSeconds:F0} s. Analyzing one posting takes {msPerPosting:F1} ms.");
md.AppendLine();
md.AppendLine("| Test | Items | Right family | Right family in top 3 |");
md.AppendLine("|---|---:|---:|---:|");
foreach (var (name, kind) in new[] { ("Held-out O*NET job titles", "title"), ("Held-out O*NET task statements", "task") })
{
    var e = JsonSerializer.SerializeToElement(heldOut[kind]);
    md.AppendLine($"| {name} | {e.GetProperty("rows").GetInt32():N0} | {Pct(e.GetProperty("accuracy").GetDouble())} | {Pct(e.GetProperty("top3").GetDouble())} |");
}
md.AppendLine($"| Hand-written job postings: title only | {probe.Count} | {Pct(probeTitle)} | |");
md.AppendLine($"| Hand-written job postings: posting text only | {probe.Count} | {Pct(probePosting)} | |");
md.AppendLine($"| Hand-written job postings: title 70% + text 30% (what the app uses) | {probe.Count} | {Pct(probeBoth)} | |");
md.AppendLine();
md.AppendLine($"On the hand-written postings the full analyzer finds the right family for **{familyOk} of {probe.Count}**, the exact O*NET occupation for " +
              $"**{occupationOk} of {probe.Count}**, and the pay for **{salaryFound} of the {withPay}** postings that state it.");
md.AppendLine();
md.AppendLine("## Every posting, and what JobPilot found");
md.AppendLine();
md.AppendLine("| Posting | Family (expected) | Occupation found | Pay | Work mode | Skills |");
md.AppendLine("|---|---|---|---|---|---|");
foreach (var (p, a) in results)
{
    var fam = a.Family?.Code == p.Family ? $"✅ {a.Family?.Name}" : $"❌ {a.Family?.Name} ({families.GetValueOrDefault(p.Family)})";
    var occ = a.Occupation is null ? "none" : $"{(OccupationOk(p, a) ? "✅" : "❌")} {a.Occupation.Title}";
    md.AppendLine($"| {p.Title} | {fam} | {occ} | {a.Salary?.Text ?? ""} | {a.WorkMode ?? ""} | {string.Join(", ", a.Skills)} |");
}
md.AppendLine();
md.AppendLine("Data: O*NET 31.0 Database by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), used under the CC BY 4.0 license.");
File.WriteAllText(Path.Combine(reports, "RESULTS.md"), md.ToString());
Console.WriteLine($"Wrote {reports}/metrics.json and RESULTS.md");

static string Pct(double x) => (x * 100).ToString("F1") + "%";
