// Trains the message-safety model, measures it honestly and saves it for the chat app.
//
//   dotnet run --project src/StrangerChat.Trainer
//
// 1. Splits the public data: 70% to train, 10% to compare settings, 20% held back for the final score.
// 2. Trains each candidate setting and keeps the one that catches every label best on the 10%.
//    On the same 10% it picks the blocking threshold: block at most 2% of friendly messages.
// 3. Scores the winner once on the held-back 20% (same style as the training data)
//    and on a hand-written set of chat messages (data/chat_probe.csv) the model never saw.
// 4. Retrains the winner on 100% of the data and saves models/message-safety.zip.
// 5. Writes reports/metrics.json and reports/RESULTS.md.

using System.Diagnostics;
using System.Globalization;
using System.Text;
using System.Text.Json;
using Microsoft.ML;
using StrangerChat.Safety;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
CultureInfo.CurrentCulture = CultureInfo.InvariantCulture;

var root = MessageData.FindProjectRoot(Directory.GetCurrentDirectory());
var rows = MessageData.Load(Path.Combine(root, "data", "messages.csv"));
var probe = MessageData.Load(Path.Combine(root, "data", "chat_probe.csv"));
Console.WriteLine($"Loaded {rows.Count:N0} training messages: " +
    string.Join(", ", rows.GroupBy(r => r.Label).OrderBy(g => g.Key).Select(g => $"{g.Key} {g.Count():N0}")));

var (train, test) = ModelTrainer.Split(rows);
var (fit, validation) = ModelTrainer.Split(train, testFraction: 0.125);

// Compare the candidate settings on the validation set only.
var comparison = new List<(ModelSettings Settings, double BalancedRecall, double Seconds)>();
var drafts = new Dictionary<ModelSettings, SafetyFilter>();
foreach (var candidate in ModelTrainer.Candidates)
{
    var watch = Stopwatch.StartNew();
    var (candidateModel, _) = ModelTrainer.Train(fit, candidate);
    var seconds = watch.Elapsed.TotalSeconds;
    drafts[candidate] = new SafetyFilter(candidateModel);
    var score = Evaluate(drafts[candidate], validation).BalancedRecall;
    comparison.Add((candidate, score, seconds));
    Console.WriteLine($"  {candidate.Name,-50} balanced recall {Pct(score)}  ({seconds:F0} s)");
}
var best = comparison.MaxBy(c => c.BalancedRecall).Settings;
Console.WriteLine($"Best setting: {best.Name}" + (best == ModelTrainer.Default ? "" : $"  (note: ModelTrainer.Default is {ModelTrainer.Default.Name})"));

var threshold = ModelTrainer.ChooseThreshold(drafts[best], validation);
Console.WriteLine($"Block threshold: {threshold:F3} (blocks at most {Pct(ModelTrainer.MaxSafeBlocked, 0)} of friendly validation messages)");

var clock = Stopwatch.StartNew();
var (model, _) = ModelTrainer.Train(train, best);
var trainSeconds = clock.Elapsed.TotalSeconds;
Console.WriteLine($"Trained the best setting on {train.Count:N0} messages in {trainSeconds:F1} s");

var filter = new SafetyFilter(model, threshold);
var heldOut = Evaluate(filter, test);
var chat = Evaluate(filter, probe);

// Speed: how long one message takes to check, measured on the chat set.
foreach (var r in probe) filter.Check(r.Text);   // warm-up
clock.Restart();
const int reps = 20;
for (var i = 0; i < reps; i++) foreach (var r in probe) filter.Check(r.Text);
var msPerMessage = clock.Elapsed.TotalMilliseconds / (reps * probe.Count);

Print("Held-out public data (20%)", heldOut);
Print("Hand-written chat messages", chat);
Console.WriteLine($"Speed: {msPerMessage:F3} ms per message");

// Final model: all the data.
clock.Restart();
var (finalModel, schema) = ModelTrainer.Train(rows, best);
var modelPath = Path.Combine(root, "models", "message-safety.zip");
ModelTrainer.Save(finalModel, schema, modelPath);
ModelTrainer.SaveThreshold(modelPath, threshold);
Console.WriteLine($"Saved the final model ({new FileInfo(modelPath).Length / 1e6:F1} MB) to {modelPath}");

// Export the same model to ONNX, so the Python edition (Hugging Face Space) runs exactly this model,
// plus reference scores that the Python side must reproduce (its parity test).
var onnxPath = Path.ChangeExtension(modelPath, ".onnx");
try
{
    var ml = new MLContext(seed: 42);
    var sample = ml.Data.LoadFromEnumerable(new[] { new MessageInput { Text = "hello", Label = Labels.Safe, Weight = 1f } });
    using (var stream = File.Create(onnxPath)) ml.Model.ConvertToOnnx(finalModel, sample, stream);
    Console.WriteLine($"Exported ONNX model ({new FileInfo(onnxPath).Length / 1e6:F1} MB) to {onnxPath}");
}
catch (Exception ex)
{
    Console.WriteLine($"ONNX export failed: {ex.GetType().Name}: {ex.Message}");
    if (File.Exists(onnxPath)) File.Delete(onnxPath);
}
var finalFilter = new SafetyFilter(finalModel, threshold);
var reference = probe.Concat(test.Take(1000)).Select(r =>
{
    var v = finalFilter.Check(r.Text);
    return new { text = r.Text, clean = TextCleaner.ForModel(r.Text), label = v.Label, allowed = v.Allowed, risk = v.Risk, scores = v.Scores };
});
File.WriteAllText(Path.Combine(root, "models", "parity_reference.json"), JsonSerializer.Serialize(reference));

var reports = Directory.CreateDirectory(Path.Combine(root, "reports")).FullName;
var metrics = new
{
    data = new
    {
        total = rows.Count,
        by_label = rows.GroupBy(r => r.Label).ToDictionary(g => g.Key, g => g.Count()),
        by_source = rows.GroupBy(r => r.Source).ToDictionary(g => g.Key, g => g.Count()),
        train = train.Count,
        test = test.Count,
        chat_probe = probe.Count,
    },
    block_threshold = Math.Round(filter.BlockThreshold, 4),
    threshold_rule = $"lowest risk threshold that blocks at most {Pct(ModelTrainer.MaxSafeBlocked, 0)} of friendly validation messages",
    chosen_setting = best.Name,
    setting_comparison = comparison.Select(c => new { setting = c.Settings.Name, balanced_recall_validation = Math.Round(c.BalancedRecall, 4), train_seconds = Math.Round(c.Seconds, 1) }),
    train_seconds = Math.Round(trainSeconds, 1),
    ms_per_message = Math.Round(msPerMessage, 3),
    held_out = heldOut.Summary(),
    chat_probe = chat.Summary(),
    chat_probe_messages = chat.Items.Select(i => new { text = i.Text, expected = i.Expected, verdict = i.Verdict, blocked = !i.Allowed, risk = Math.Round(i.Risk, 3) }),
};
File.WriteAllText(Path.Combine(reports, "metrics.json"), JsonSerializer.Serialize(metrics, new JsonSerializerOptions { WriteIndented = true }));
File.WriteAllText(Path.Combine(reports, "RESULTS.md"), Markdown(heldOut, chat, rows.Count, trainSeconds, msPerMessage, filter.BlockThreshold, comparison, best));
Console.WriteLine($"Wrote {reports}/metrics.json and RESULTS.md");

static string Pct(double x, int decimals = 1) => (x * 100).ToString("F" + decimals) + "%";

static Evaluation Evaluate(SafetyFilter filter, IReadOnlyList<MessageRow> rows) =>
    new(rows.Select(r =>
    {
        var v = filter.Check(r.Text);
        return new Item(r.Text, r.Label, v.Label, v.Allowed, v.Risk);
    }).ToList());

static void Print(string title, Evaluation e)
{
    Console.WriteLine($"\n{title} ({e.Items.Count:N0} messages)");
    Console.WriteLine($"  correct label: {Pct(e.Accuracy)}   harmful blocked: {Pct(e.HarmfulBlocked)}   safe wrongly blocked: {Pct(e.SafeBlocked)}");
    foreach (var label in Labels.All) Console.WriteLine($"  {label,-8} caught {Pct(e.Recall(label))}  precision {Pct(e.Precision(label))}");
}

static string Markdown(Evaluation heldOut, Evaluation chat, int total, double trainSeconds, double ms, float threshold,
    List<(ModelSettings Settings, double BalancedRecall, double Seconds)> comparison, ModelSettings best)
{
    var sb = new StringBuilder();
    sb.AppendLine("# Message-safety model: results");
    sb.AppendLine();
    sb.AppendLine($"ML.NET multiclass logistic regression ({best.Name}) on words, word pairs and 4-letter pieces. Trained on {total:N0} public messages; " +
                  $"training takes {trainSeconds:F0} s and checking a message takes {ms:F3} ms. A message is blocked when the model gives " +
                  $"it at least a {Pct(threshold, 0)} chance of being Abusive or Spam. That threshold was chosen on a validation set " +
                  $"as the lowest one that blocks at most {Pct(ModelTrainer.MaxSafeBlocked, 0)} of friendly messages.");
    sb.AppendLine();
    sb.AppendLine("| Test set | Messages | Correct label | Harmful messages blocked | Safe messages wrongly blocked |");
    sb.AppendLine("|---|---:|---:|---:|---:|");
    sb.AppendLine($"| Held-out public data (20%, never trained on) | {heldOut.Items.Count:N0} | {Pct(heldOut.Accuracy)} | {Pct(heldOut.HarmfulBlocked)} | {Pct(heldOut.SafeBlocked)} |");
    sb.AppendLine($"| Hand-written chat messages (`data/chat_probe.csv`) | {chat.Items.Count:N0} | {Pct(chat.Accuracy)} | {Pct(chat.HarmfulBlocked)} | {Pct(chat.SafeBlocked)} |");
    sb.AppendLine();
    sb.AppendLine("| Label | Caught (held-out) | Precision (held-out) | Caught (chat) | Precision (chat) |");
    sb.AppendLine("|---|---:|---:|---:|---:|");
    foreach (var label in Labels.All)
        sb.AppendLine($"| {label} | {Pct(heldOut.Recall(label))} | {Pct(heldOut.Precision(label))} | {Pct(chat.Recall(label))} | {Pct(chat.Precision(label))} |");
    sb.AppendLine();
    sb.AppendLine("## Settings compared (on a separate 10% validation set)");
    sb.AppendLine();
    sb.AppendLine("| Setting | Balanced recall (validation) | Training time |");
    sb.AppendLine("|---|---:|---:|");
    foreach (var c in comparison)
        sb.AppendLine($"| {(c.Settings == best ? "**" + c.Settings.Name + "** (chosen)" : c.Settings.Name)} | {Pct(c.BalancedRecall)} | {c.Seconds:F0} s |");
    sb.AppendLine();
    sb.AppendLine("Balanced recall is the average share caught across Safe, Abusive and Spam, so the rare Spam label counts as much as the others.");
    sb.AppendLine();
    sb.AppendLine("## Every chat message the model got wrong");
    sb.AppendLine();
    sb.AppendLine("| Message | Expected | Model said | Risk |");
    sb.AppendLine("|---|---|---|---:|");
    foreach (var i in chat.Items.Where(i => i.Verdict != i.Expected))
        sb.AppendLine($"| {i.Text.Replace("|", "/")} | {i.Expected} | {i.Verdict} | {Pct(i.Risk, 0)} |");
    return sb.ToString();
}

record Item(string Text, string Expected, string Verdict, bool Allowed, float Risk);

record Evaluation(List<Item> Items)
{
    public double Accuracy => Items.Count(i => i.Verdict == i.Expected) / (double)Items.Count;
    public double HarmfulBlocked => Rate(Items.Where(i => i.Expected != Labels.Safe), i => !i.Allowed);
    public double SafeBlocked => Rate(Items.Where(i => i.Expected == Labels.Safe), i => !i.Allowed);
    public double Recall(string label) => Rate(Items.Where(i => i.Expected == label), i => i.Verdict == label);
    public double Precision(string label) => Rate(Items.Where(i => i.Verdict == label), i => i.Expected == label);
    public double BalancedRecall => Labels.All.Average(l => Recall(l));

    public object Summary() => new
    {
        messages = Items.Count,
        accuracy = Math.Round(Accuracy, 4),
        balanced_recall = Math.Round(BalancedRecall, 4),
        harmful_blocked = Math.Round(HarmfulBlocked, 4),
        safe_wrongly_blocked = Math.Round(SafeBlocked, 4),
        per_label = Labels.All.ToDictionary(l => l, l => new { caught = Math.Round(Recall(l), 4), precision = Math.Round(Precision(l), 4) }),
    };

    private static double Rate(IEnumerable<Item> items, Func<Item, bool> hit)
    {
        var list = items.ToList();
        return list.Count == 0 ? 0 : list.Count(hit) / (double)list.Count;
    }
}
