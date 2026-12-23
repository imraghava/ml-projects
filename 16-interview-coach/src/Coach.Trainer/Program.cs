// Trains the STAR sentence classifier and measures it honestly.
//
//   dotnet run --project src/Coach.Trainer              # writes reports/ and src/Coach.Core/Resources/model.txt
//   dotnet run --project src/Coach.Trainer -- /tmp/out   # writes the same files under /tmp/out (CI re-check)
//
// Data: 4,000 SYNTHETIC answers for training (Generator.cs), 12 hand-written answers (data/dev_answers.txt) to
// choose the settings, and 30 hand-written answers (data/test_answers.txt) used once, for the final numbers.

using System.Globalization;
using System.Text;
using System.Text.Json;
using InterviewCoach;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

string root = FindRoot();
string outRoot = args.Length > 0 ? args[0] : root;
const uint TrainSeed = 20261217, SynthTestSeed = 777, SgdSeed = 42;
const int TrainCount = 4000, Epochs = 6;

var train = Generator.Make(TrainCount, TrainSeed);
var synthTest = Generator.Make(1000, SynthTestSeed);
var dev = Data.Load(Path.Combine(root, "data", "dev_answers.txt"));
var test = Data.Load(Path.Combine(root, "data", "test_answers.txt"));
Console.WriteLine($"train {train.Count} synthetic answers ({train.Sum(a => a.Sentences.Count)} sentences), dev {dev.Count} hand-written, test {test.Count} hand-written ({test.Sum(a => a.Sentences.Count)} sentences)");

// ---- choose L2 and the sequence weight on the hand-written DEV set only ----
double[] l2s = { 1e-6, 1e-5, 1e-4, 1e-3 };
double[] seqs = { 0, 0.25, 0.5, 1.0, 1.5, 2.0 };
var grid = new List<object>();
(double l2, double seq, double f1) best = (0, 0, -1);
foreach (var l2 in l2s)
{
    var m = Model.Train(train, l2, Epochs, SgdSeed);
    foreach (var seq in seqs)
    {
        m.SeqWeight = seq;
        var s = Evaluate(dev, a => m.Decode(a.Sentences).labels);
        grid.Add(new { l2, seq, dev_macro_f1 = R(s.MacroF1Star), dev_accuracy = R(s.Accuracy) });
        Console.WriteLine($"  l2={l2:0e0} seq={seq:0.00}  dev macro-F1 {s.MacroF1Star:0.000}  acc {s.Accuracy:0.000}");
        if (s.MacroF1Star > best.f1 + 1e-9) best = (l2, seq, s.MacroF1Star);
    }
}
Console.WriteLine($"chosen on dev: l2={best.l2:0e0} seq={best.seq}");

var model = Model.Train(train, best.l2, Epochs, SgdSeed);
model.SeqWeight = best.seq;

// ---- the test set, used once ----
var methods = new (string name, Func<Answer, IReadOnlyList<Part>> run)[]
{
    ("Always \"Action\" (majority)", a => Baselines.Majority(a.Sentences)),
    ("Position only (first fifth = S, ...)", a => Baselines.Position(a.Sentences)),
    ("Keyword rules + position", a => Baselines.Keywords(a.Sentences)),
    ("Model, each sentence on its own", a => model.ClassifyEach(a.Sentences)),
    ("Model + sentence order (Viterbi)", a => model.Decode(a.Sentences).labels),
};
var rows = new List<Dictionary<string, object>>();
foreach (var (name, run) in methods)
{
    var s = Evaluate(test, run);
    var miss = Missing(test, run);
    var row = new Dictionary<string, object>
    {
        ["method"] = name,
        ["accuracy"] = R(s.Accuracy),
        ["macro_f1_star"] = R(s.MacroF1Star),
        ["f1"] = Enum.GetValues<Part>().ToDictionary(p => p.ToString(), p => R(s.F1(p))),
        ["missing_parts_caught"] = miss.caught,
        ["missing_parts_total"] = miss.total,
        ["false_alarms"] = miss.falseAlarms,
        ["score_mae"] = R(ScoreError(test, run)),
    };
    rows.Add(row);
    Console.WriteLine($"{name,-40} acc {s.Accuracy:0.000}  macro-F1 {s.MacroF1Star:0.000}  missing {miss.caught}/{miss.total}  false alarms {miss.falseAlarms}  score error {ScoreError(test, run):0.0}");
}
var final = Evaluate(test, a => model.Decode(a.Sentences).labels);
var synth = Evaluate(synthTest, a => model.Decode(a.Sentences).labels);
Console.WriteLine($"same model on 1,000 unseen SYNTHETIC answers: acc {synth.Accuracy:0.000} (the gap to the hand-written test shows how much the templates flatter it)");

var confusion = new List<int[]>();
for (int g = 0; g < Parts.Count; g++)
{
    var r = new int[Parts.Count];
    for (int p = 0; p < Parts.Count; p++) r[p] = final.Confusion[g, p];
    confusion.Add(r);
}

var results = new Dictionary<string, object>
{
    ["data"] = new Dictionary<string, object>
    {
        ["train_answers"] = train.Count,
        ["train_sentences"] = train.Sum(a => a.Sentences.Count),
        ["dev_answers"] = dev.Count,
        ["dev_sentences"] = dev.Sum(a => a.Sentences.Count),
        ["test_answers"] = test.Count,
        ["test_sentences"] = test.Sum(a => a.Sentences.Count),
        ["test_label_counts"] = Enum.GetValues<Part>().ToDictionary(p => p.ToString(), p => test.Sum(a => a.Labels.Count(l => l == p))),
    },
    ["chosen"] = new Dictionary<string, object> { ["l2"] = best.l2, ["seq_weight"] = best.seq, ["epochs"] = Epochs, ["features"] = model.Names.Count },
    ["dev_grid"] = grid,
    ["test"] = rows,
    ["test_confusion"] = new Dictionary<string, object> { ["order"] = "rows = true part, columns = predicted, S T A R O", ["matrix"] = confusion },
    ["synthetic_test_accuracy"] = R(synth.Accuracy),
};

Directory.CreateDirectory(Path.Combine(outRoot, "reports"));
string json = JsonSerializer.Serialize(results, new JsonSerializerOptions { WriteIndented = true });
File.WriteAllText(Path.Combine(outRoot, "reports", "results.json"), json + "\n");
File.WriteAllText(Path.Combine(outRoot, "reports", "RESULTS.md"), Markdown());
string modelDir = Path.Combine(outRoot, "src", "Coach.Core", "Resources");
Directory.CreateDirectory(modelDir);
File.WriteAllText(Path.Combine(modelDir, "model.txt"), model.Save());
Console.WriteLine($"wrote {outRoot}/reports/results.json, RESULTS.md and the model ({model.Names.Count} features)");

// ---------------------------------------------------------------------------------------------

static double R(double x) => Math.Round(x, 4);
static string Pct(double x) => $"{x * 100:0.0}%";

static Scores Evaluate(IEnumerable<Answer> answers, Func<Answer, IReadOnlyList<Part>> run)
{
    var s = new Scores();
    foreach (var a in answers) s.Add(a.Labels, run(a));
    return s;
}

// Answer level: a STAR part that the hand labels say is missing; does the method also find it missing?
static (int caught, int total, int falseAlarms) Missing(IEnumerable<Answer> answers, Func<Answer, IReadOnlyList<Part>> run)
{
    int caught = 0, total = 0, fa = 0;
    foreach (var a in answers)
    {
        var pred = run(a);
        foreach (var p in new[] { Part.S, Part.T, Part.A, Part.R })
        {
            bool goldHas = a.Labels.Contains(p), predHas = pred.Contains(p);
            if (!goldHas) { total++; if (!predHas) caught++; }
            else if (!predHas) fa++;
        }
    }
    return (caught, total, fa);
}

// Mean absolute difference between the STAR score from predicted labels and from the hand labels
static double ScoreError(IReadOnlyList<Answer> answers, Func<Answer, IReadOnlyList<Part>> run)
{
    double tot = 0;
    foreach (var a in answers)
    {
        var pred = run(a);
        var gold = Coach.Score(a.Sentences.Select((s, i) => new SentenceView(s, a.Labels[i], 1, Array.Empty<string>())).ToList()).Score;
        var mine = Coach.Score(a.Sentences.Select((s, i) => new SentenceView(s, pred[i], 1, Array.Empty<string>())).ToList()).Score;
        tot += Math.Abs(gold - mine);
    }
    return tot / answers.Count;
}

string Markdown()
{
    var sb = new StringBuilder();
    sb.AppendLine("# Results (written by src/Coach.Trainer)");
    sb.AppendLine();
    sb.AppendLine($"Trained on {train.Count:N0} synthetic answers ({train.Sum(a => a.Sentences.Count):N0} sentences). Settings chosen on {dev.Count} hand-written dev answers: L2 = {best.l2:0e0}, sequence weight = {best.seq}. ");
    sb.AppendLine($"Tested once on **{test.Count} hand-written answers ({test.Sum(a => a.Sentences.Count)} sentences)** that the model never saw.");
    sb.AppendLine();
    sb.AppendLine("| Method | Accuracy | Macro-F1 (S,T,A,R) | F1 S | F1 T | F1 A | F1 R | Missing parts caught | False alarms | Score error |");
    sb.AppendLine("|---|---|---|---|---|---|---|---|---|---|");
    foreach (var r in rows)
    {
        var f = (Dictionary<string, double>)r["f1"];
        sb.AppendLine($"| {r["method"]} | {Pct((double)r["accuracy"])} | {(double)r["macro_f1_star"]:0.000} | {f["S"]:0.00} | {f["T"]:0.00} | {f["A"]:0.00} | {f["R"]:0.00} | {r["missing_parts_caught"]} of {r["missing_parts_total"]} | {r["false_alarms"]} | {(double)r["score_mae"]:0.0} |");
    }
    sb.AppendLine();
    sb.AppendLine("*Missing parts caught*: answers where the hand labels have no Situation, Task, Action or Result, and the method also finds none. *False alarms*: the method says a part is missing that is there. *Score error*: average gap, in points out of 100, between the STAR score from the method's labels and from the hand labels.");
    sb.AppendLine();
    sb.AppendLine($"The same model scores {Pct(synth.Accuracy)} on 1,000 unseen synthetic answers, so the templates are much easier than real writing.");
    sb.AppendLine();
    sb.AppendLine("Confusion matrix of the final model on the test set (rows = true part, columns = predicted):");
    sb.AppendLine();
    sb.AppendLine("| true \\ predicted | S | T | A | R | O |");
    sb.AppendLine("|---|---|---|---|---|---|");
    for (int g = 0; g < Parts.Count; g++)
        sb.AppendLine($"| {(Part)g} | {string.Join(" | ", Enumerable.Range(0, Parts.Count).Select(p => final.Confusion[g, p]))} |");
    return sb.ToString();
}

static string FindRoot()
{
    var d = new DirectoryInfo(Directory.GetCurrentDirectory());
    while (d != null && !File.Exists(Path.Combine(d.FullName, "data", "test_answers.txt"))) d = d.Parent;
    return d?.FullName ?? throw new DirectoryNotFoundException("run from inside 16-interview-coach");
}
