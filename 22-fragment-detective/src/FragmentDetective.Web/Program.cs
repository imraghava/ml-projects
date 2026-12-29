// Fragment Detective web app: an ASP.NET Core minimal API and a static page. Upload any file and see what the
// ML.NET model thinks each 512-byte block is, or try the built-in "evidence image" of mixed blocks from test files.
// Nothing is stored: uploads are read in memory and dropped.

using System.Globalization;
using System.Text.Json;
using FragmentDetective;
using Microsoft.AspNetCore.Http.Features;

CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
const long MaxUpload = 8 * 1024 * 1024;
const int MaxBlocks = 4096;

var builder = WebApplication.CreateBuilder(args);
builder.Services.Configure<FormOptions>(o => o.MultipartBodyLengthLimit = MaxUpload + 64 * 1024);
builder.WebHost.ConfigureKestrel(k => k.Limits.MaxRequestBodySize = MaxUpload + 64 * 1024);
builder.Services.ConfigureHttpJsonOptions(o => o.SerializerOptions.PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower);

var root = FragmentData.FindRoot(AppContext.BaseDirectory);
var modelPath = Path.Combine(root, "models", "fragment-model.zip");
var detector = Detector.Load(modelPath);
var resultsPath = Path.Combine(root, "reports", "results.json");
var evidence = Evidence.Build(FragmentData.Load(Path.Combine(root, "data")));

var app = builder.Build();
app.UseDefaultFiles();
app.UseStaticFiles();

app.MapGet("/health", () => Results.Ok(new { status = "ok", classes = detector.Classes.Length }));

app.MapGet("/api/info", () => Results.Ok(new
{
    types = FragmentData.Types.Select(t => new { id = t, name = FragmentData.Names[t] }),
    block_size = Features.BlockSize, max_upload_mb = MaxUpload / (1024 * 1024), max_blocks = MaxBlocks,
}));

app.MapGet("/model.json", () => Results.File(Path.Combine(root, "models", "model.json"), "application/json"));
app.MapGet("/evidence.json", () => Results.File(Path.Combine(root, "models", "evidence.json"), "application/json"));
app.MapGet("/results.json", () => File.Exists(resultsPath) ? Results.File(resultsPath, "application/json") : Results.NotFound());

app.MapPost("/api/scan", async (HttpRequest req) =>
{
    if (!req.HasFormContentType) return Results.BadRequest(new { error = "send the file as multipart form data, field 'file'" });
    var form = await req.ReadFormAsync();
    var file = form.Files.GetFile("file");
    if (file is null || file.Length == 0) return Results.BadRequest(new { error = "no file" });
    if (file.Length > MaxUpload) return Results.BadRequest(new { error = $"files up to {MaxUpload / (1024 * 1024)} MB" });
    using var ms = new MemoryStream();
    await file.CopyToAsync(ms);
    return Results.Ok(Scan.Run(detector, ms.ToArray(), file.FileName, MaxBlocks));
}).DisableAntiforgery();

app.MapGet("/api/evidence", () => Results.Ok(Scan.RunEvidence(detector, evidence)));

app.Run();

public partial class Program { }
