// A tiny bridge so other languages can use the exact same ML.NET model and safety rules.
// It reads one JSON object per line from stdin, {"text": "..."}, and writes one verdict per line:
// {"allowed":true,"label":"Safe","risk":0.04,"reason":null,"scores":{...},"masked":"...","hidden":false}
// The Python edition on Hugging Face starts it once and keeps it running.
//
//   StrangerChat.Scorer [path/to/message-safety.zip]

using System.Text.Json;
using StrangerChat.Safety;

var modelPath = args.Length > 0 ? args[0] : Path.Combine(AppContext.BaseDirectory, "message-safety.zip");
var filter = SafetyFilter.Load(modelPath);
var output = new StreamWriter(Console.OpenStandardOutput()) { AutoFlush = true };
var json = new JsonSerializerOptions(JsonSerializerDefaults.Web);

output.WriteLine(JsonSerializer.Serialize(new { ready = true, threshold = filter.BlockThreshold }, json));
while (Console.ReadLine() is { } line)
{
    string text;
    try
    {
        text = JsonDocument.Parse(line).RootElement.GetProperty("text").GetString() ?? "";
    }
    catch (Exception ex) when (ex is JsonException or KeyNotFoundException or InvalidOperationException)
    {
        output.WriteLine(JsonSerializer.Serialize(new { error = "expected {\"text\": \"...\"}" }, json));
        continue;
    }
    var verdict = filter.Check(text);
    var (masked, hidden) = PrivacyGuard.Mask(text);
    output.WriteLine(JsonSerializer.Serialize(new
    {
        allowed = verdict.Allowed,
        label = verdict.Label,
        risk = verdict.Risk,
        reason = verdict.Reason,
        scores = verdict.Scores,
        masked,
        hidden,
    }, json));
}
