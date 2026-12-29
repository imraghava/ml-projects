// Trains and measures the fragment classifier, then saves it for the web app.
//
//   dotnet run -c Release --project src/FragmentDetective.Trainer
//
// 1. Loads data/fragments.bin + fragments.csv: 512-byte blocks cut from the middle of files of 14 types, already split
//    by FILE into train (120 files per type), validation (40) and test (50), 3 blocks per file.
// 2. Trains each candidate ML.NET model on train and keeps the one with the best validation accuracy.
// 3. Retrains the winner on train + validation and scores it ONCE on the test blocks, next to two baselines:
//    a magic-number check (what header-based tools do) and an entropy nearest-centroid rule.
// 4. Writes models/fragment-model.zip, reports/results.json, reports/RESULTS.md and the Tableau data in tableau/.

using System.Diagnostics;
using System.Globalization;
using System.Text;
using System.Text.Json;
using FragmentDetective;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

var root = FragmentData.FindRoot(Directory.GetCurrentDirectory());
var all = FragmentData.Load(Path.Combine(root, "data"));
var train = all.Where(f => f.Split == "train").ToList();
var val = all.Where(f => f.Split == "val").ToList();
var test = all.Where(f => f.Split == "test").ToList();
Console.WriteLine($"Blocks: train {train.Count}, validation {val.Count}, test {test.Count} ({FragmentData.Types.Length} types)");
static IEnumerable<(string, byte[])> Rows(IEnumerable<Fragment> fs) => fs.Select(f => (f.Type, f.Bytes));

// 1. Choose the model on validation only.
var comparison = new List<object>();
ModelSettings? best = null;
double bestAcc = -1;
foreach (var s in Detector.Candidates)
{
    var watch = Stopwatch.StartNew();
    var d = Detector.Train(Rows(train), s);
    var guesses = d.PredictMany(val.Select(f => f.Bytes).ToList());
    double acc = val.Zip(guesses).Count(p => p.First.Type == p.Second.Type) / (double)val.Count;
    Console.WriteLine($"  {s.Name,-62} validation accuracy {acc:P1}  ({watch.Elapsed.TotalSeconds:F0} s)");
    comparison.Add(new { setting = s.Name, validation_accuracy = Math.Round(acc * 100, 1), seconds = Math.Round(watch.Elapsed.TotalSeconds, 1) });
    if (acc > bestAcc + 1e-12) { bestAcc = acc; best = s; }
}
Console.WriteLine($"Chosen: {best!.Name}");

// 2. Final model on train + validation, scored once on test.
var clock = Stopwatch.StartNew();
var model = Detector.Train(Rows(train.Concat(val)), best);
double trainSeconds = clock.Elapsed.TotalSeconds;
var testGuesses = model.PredictMany(test.Select(f => f.Bytes).ToList());
clock.Restart();
foreach (var f in test.Take(500)) model.Predict(f.Bytes);
double msPerBlock = clock.Elapsed.TotalMilliseconds / 500;

var magic = test.Select(f => Baselines.MagicBytes(f.Bytes)).ToList();
var centroid = new Baselines.EntropyCentroid(Rows(train.Concat(val)));
var entropyGuess = test.Select(f => centroid.Predict(f.Bytes)).ToList();
var modelGuess = testGuesses.Select(g => g.Type).ToList();

var types = FragmentData.Types;
object Score(List<string> guess, string name)
{
    int n = test.Count;
    double acc = test.Zip(guess).Count(p => p.First.Type == p.Second) / (double)n;
    double macroF1 = types.Average(t => F1(guess, t).F1);
    return new { method = name, accuracy = Math.Round(acc * 100, 1), macro_f1 = Math.Round(macroF1 * 100, 1),
                 unknown = Math.Round(guess.Count(g => g == "unknown") * 100.0 / n, 1) };
}
(double P, double R, double F1) F1(List<string> guess, string t)
{
    int tp = test.Zip(guess).Count(p => p.First.Type == t && p.Second == t);
    int predicted = guess.Count(g => g == t), actual = test.Count(f => f.Type == t);
    double p = predicted == 0 ? 0 : tp / (double)predicted, r = actual == 0 ? 0 : tp / (double)actual;
    return (p, r, p + r == 0 ? 0 : 2 * p * r / (p + r));
}
double top2 = test.Zip(testGuesses).Count(p => p.Second.Top.Take(2).Any(x => x.Type == p.First.Type)) / (double)test.Count;
double chance = 100.0 / types.Length;

var methods = new[]
{
    Score(magic, "Magic-number check (header-based tools)"),
    Score(entropyGuess, "Entropy nearest-centroid rule"),
    Score(modelGuess, $"ML.NET: {best.Name}"),
};
var perType = types.Select(t =>
{
    var m = F1(modelGuess, t);
    var e = F1(entropyGuess, t);
    var confusedWith = test.Zip(modelGuess).Where(p => p.First.Type == t && p.Second != t).GroupBy(p => p.Second)
        .OrderByDescending(g => g.Count()).ThenBy(g => g.Key, StringComparer.Ordinal).Select(g => g.Key).FirstOrDefault() ?? "";
    return new { type = t, name = FragmentData.Names[t], blocks = test.Count(f => f.Type == t), precision = Math.Round(m.P * 100, 1),
                 recall = Math.Round(m.R * 100, 1), f1 = Math.Round(m.F1 * 100, 1), entropy_rule_recall = Math.Round(e.R * 100, 1),
                 most_confused_with = confusedWith };
}).ToList();
var confusion = types.SelectMany(t => types.Select(p => new { actual = t, predicted = p,
    count = test.Zip(modelGuess).Count(x => x.First.Type == t && x.Second == p) })).ToList();

var results = new
{
    data = new { block_bytes = Features.BlockSize, types = types.Length, train_blocks = train.Count, validation_blocks = val.Count,
                 test_blocks = test.Count, blocks_per_file = 3, features = Features.Count },
    model_choice = comparison, chosen = best.Name,
    test = new { methods, top2_accuracy = Math.Round(top2 * 100, 1), chance = Math.Round(chance, 1), per_type = perType, confusion },
    speed = new { train_seconds = Math.Round(trainSeconds, 1), ms_per_block = Math.Round(msPerBlock, 3) },
};
Directory.CreateDirectory(Path.Combine(root, "reports"));
Directory.CreateDirectory(Path.Combine(root, "models"));
Directory.CreateDirectory(Path.Combine(root, "tableau"));
model.Save(Path.Combine(root, "models", "fragment-model.zip"));
model.ExportJson(Path.Combine(root, "models", "model.json"));
// The demo "evidence image" for the web page: two test files of each type, all three blocks, files shuffled.
{
    var files = test.GroupBy(f => f.Source).OrderBy(g => g.Key, StringComparer.Ordinal).ToList();
    var pick = types.SelectMany(t => files.Where(g => g.First().Type == t).Take(2)).ToList();
    var rngE = new Random(2026);
    var order = pick.OrderBy(_ => rngE.Next()).SelectMany(g => g.OrderBy(f => f.Offset)).ToList();
    var ev = order.Select(f => new { type = f.Type, file = f.Source, bytes = Convert.ToBase64String(f.Bytes) });
    File.WriteAllText(Path.Combine(root, "models", "evidence.json"), JsonSerializer.Serialize(ev));
    // C# predictions for every test block, for the browser parity check
    var parity = test.Select((f, i) => new { index = f.Index, type = testGuesses[i].Type, confidence = Math.Round(testGuesses[i].Confidence, 5) });
    File.WriteAllText(Path.Combine(root, "models", "parity_reference.json"), JsonSerializer.Serialize(parity));
}
var json = JsonSerializer.Serialize(results, new JsonSerializerOptions { WriteIndented = true });
File.WriteAllText(Path.Combine(root, "reports", "results.json"), json + "\n");

// RESULTS.md
var md = new StringBuilder();
md.AppendLine("# Results (written by src/FragmentDetective.Trainer)\n");
md.AppendLine($"{test.Count} test blocks of {Features.BlockSize} bytes from {test.Count / 3} files the model never saw, {types.Length} file types. Chance: {chance:F1}%.\n");
md.AppendLine("## Choosing the model (validation blocks only)\n\n| Setting | Validation accuracy |\n|---|---|");
foreach (dynamic c in comparison) md.AppendLine($"| {c.setting} | {c.validation_accuracy:F1}% |");
md.AppendLine($"\nChosen: **{best.Name}**, then retrained on train + validation.\n");
md.AppendLine("## Held-out test\n\n| Method | Accuracy | Macro F1 | Answers \"unknown\" |\n|---|---|---|---|");
foreach (dynamic m in methods) md.AppendLine($"| {m.method} | {m.accuracy:F1}% | {m.macro_f1:F1}% | {m.unknown:F1}% |");
md.AppendLine($"\nRight type in the model's top two guesses: {top2 * 100:F1}%. Speed: {msPerBlock:F3} ms per block on one core.\n");
md.AppendLine("## Per type (ML.NET model)\n\n| Type | Precision | Recall | F1 | Entropy rule recall | Most often mistaken for |\n|---|---|---|---|---|---|");
foreach (var t in perType) md.AppendLine($"| {t.name} | {t.precision:F1}% | {t.recall:F1}% | {t.f1:F1}% | {t.entropy_rule_recall:F1}% | {t.most_confused_with} |");
File.WriteAllText(Path.Combine(root, "reports", "RESULTS.md"), md.ToString());

// Tableau data (tidy CSVs)
static string Q(string s) => s.Contains(',') || s.Contains('"') ? "\"" + s.Replace("\"", "\"\"") + "\"" : s;
var pred = new StringBuilder("block_id,actual_type,actual_name,predicted_type,predicted_name,confidence,correct,entropy_bits,printable_share,magic_check,entropy_rule,file_id\n");
for (int i = 0; i < test.Count; i++)
{
    var f = test[i];
    var x = Baselines.EntropyCentroid.Describe(f.Bytes);
    var g = testGuesses[i];
    pred.AppendLine(string.Join(",", f.Index, f.Type, Q(FragmentData.Names[f.Type]), g.Type, Q(FragmentData.Names[g.Type]),
        g.Confidence.ToString("F4"), f.Type == g.Type ? 1 : 0, (x[0] * 8).ToString("F4"), x[1].ToString("F4"), magic[i], entropyGuess[i], Q(f.Source)));
}
File.WriteAllText(Path.Combine(root, "tableau", "test_predictions.csv"), pred.ToString());
var conf = new StringBuilder("actual_type,actual_name,predicted_type,predicted_name,blocks,share_of_actual\n");
foreach (var c in confusion)
{
    int n = test.Count(f => f.Type == c.actual);
    conf.AppendLine(string.Join(",", c.actual, Q(FragmentData.Names[c.actual]), c.predicted, Q(FragmentData.Names[c.predicted]), c.count, (c.count / (double)n).ToString("F4")));
}
File.WriteAllText(Path.Combine(root, "tableau", "confusion.csv"), conf.ToString());
var pt = new StringBuilder("type,name,test_blocks,precision,recall,f1,entropy_rule_recall,most_confused_with\n");
foreach (var t in perType) pt.AppendLine(string.Join(",", t.type, Q(t.name), t.blocks, t.precision, t.recall, t.f1, t.entropy_rule_recall, t.most_confused_with));
File.WriteAllText(Path.Combine(root, "tableau", "per_type.csv"), pt.ToString());
var mt = new StringBuilder("method,accuracy,macro_f1,unknown_share\n");
foreach (dynamic m in methods) mt.AppendLine($"{Q(m.method)},{m.accuracy},{m.macro_f1},{m.unknown}");
File.WriteAllText(Path.Combine(root, "tableau", "methods.csv"), mt.ToString());

Console.WriteLine(md.ToString());
