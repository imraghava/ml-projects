// A tiny bridge so other languages can use the exact same ML.NET model and rules.
// Reads one JSON object per line from stdin, {"title": "...", "posting": "...", "resume": "..."},
// and writes one JobAnalysis per line, exactly as POST /api/analyze returns it.
// The Python edition on Hugging Face starts it once and keeps it running.
//
//   JobPilot.Scorer [folder containing data/ and models/job-family.zip]

using System.Text.Json;
using JobPilot.Core;

var root = args.Length > 0 ? args[0] : AppContext.BaseDirectory;
var paths = new ProjectPaths(root);
var analyzer = new JobAnalyzer(FamilyModel.Load(paths.Model), paths);
var output = new StreamWriter(Console.OpenStandardOutput()) { AutoFlush = true };
var json = new JsonSerializerOptions(JsonSerializerDefaults.Web);

output.WriteLine(JsonSerializer.Serialize(new { ready = true }, json));
while (Console.ReadLine() is { } line)
{
    try
    {
        var request = JsonDocument.Parse(line).RootElement;
        string Field(string name) => request.TryGetProperty(name, out var v) && v.ValueKind == JsonValueKind.String ? v.GetString() ?? "" : "";
        output.WriteLine(JsonSerializer.Serialize(analyzer.Analyze(Field("title"), Field("posting"), Field("resume")), json));
    }
    catch (JsonException)
    {
        output.WriteLine(JsonSerializer.Serialize(new { error = "expected {\"title\": \"...\", \"posting\": \"...\"}" }, json));
    }
}
