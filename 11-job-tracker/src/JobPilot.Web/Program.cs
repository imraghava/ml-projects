// JobPilot: a job application tracker with an ML.NET assistant.
//
//   dotnet run --project src/JobPilot.Web      then open http://localhost:5000
//
// The tracker (wwwroot/) keeps every job in the browser's own storage. The server only analyzes
// postings: POST /api/analyze returns the job family, matching O*NET occupation, pay, skills and more.
// Nothing sent to it is stored.

using JobPilot.Core;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton(sp =>
{
    var env = sp.GetRequiredService<IWebHostEnvironment>();
    var log = sp.GetRequiredService<ILoggerFactory>().CreateLogger("JobPilot");
    return JobAnalyzer.LoadOrTrain(ProjectPaths.Find(env.ContentRootPath), message => log.LogInformation("{Message}", message));
});

var app = builder.Build();
app.Services.GetRequiredService<JobAnalyzer>();   // load (or train) the model before the first request

app.UseDefaultFiles();
app.UseStaticFiles();

app.MapPost("/api/analyze", (AnalyzeRequest request, JobAnalyzer analyzer) =>
    string.IsNullOrWhiteSpace(request.Title) && string.IsNullOrWhiteSpace(request.Posting)
        ? Results.BadRequest(new { error = "Send a job title, a posting, or both." })
        : Results.Ok(analyzer.Analyze(request.Title, request.Posting, request.Resume)));

app.MapGet("/health", () => Results.Ok(new { status = "ok" }));

app.Run();

/// <summary>A job posting to analyze. The resume is optional and is used only to compare skills.</summary>
public sealed record AnalyzeRequest(string? Title, string? Posting, string? Resume);

/// <summary>Lets the integration tests start the app in memory.</summary>
public partial class Program { }
