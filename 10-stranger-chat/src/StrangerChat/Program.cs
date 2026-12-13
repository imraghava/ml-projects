// Stranger Chat: two random people chat in real time, and an ML.NET model stops abusive
// and spam messages before the other person sees them.
//
//   dotnet run --project src/StrangerChat      then open http://localhost:5000

using System.Globalization;
using StrangerChat.Chat;
using StrangerChat.Safety;

var builder = WebApplication.CreateBuilder(args);

builder.Services.AddSignalR(o => o.MaximumReceiveMessageSize = 8 * 1024);
builder.Services.AddSingleton<MatchMaker>();
builder.Services.AddSingleton<OnlineCounter>();
builder.Services.AddSingleton(new RateLimiter());
builder.Services.AddSingleton(sp =>
{
    var env = sp.GetRequiredService<IWebHostEnvironment>();
    var config = sp.GetRequiredService<IConfiguration>();
    var logger = sp.GetRequiredService<ILoggerFactory>().CreateLogger("Safety");
    var projectRoot = MessageData.FindProjectRoot(env.ContentRootPath);
    var modelPath = config["Safety:ModelPath"] ?? Path.Combine(projectRoot, "models", "message-safety.zip");
    // The block threshold is measured during training and saved next to the model;
    // set Safety:BlockThreshold only to override it.
    float? threshold = config["Safety:BlockThreshold"] is { } value ? float.Parse(value, CultureInfo.InvariantCulture) : null;
    var filter = SafetyFilter.LoadOrTrain(modelPath, Path.Combine(projectRoot, "data", "messages.csv"),
        message => logger.LogInformation("{Message}", message), threshold);
    logger.LogInformation("Safety model ready: blocking at {Threshold:P0} risk", filter.BlockThreshold);
    return filter;
});

var app = builder.Build();

// Load (or train) the model before the first person connects.
app.Services.GetRequiredService<SafetyFilter>();

app.UseDefaultFiles();
app.UseStaticFiles();
app.MapHub<ChatHub>("/chat");

app.MapGet("/health", (MatchMaker m, OnlineCounter o) => Results.Ok(new { status = "ok", online = o.Current, waiting = m.Waiting, chatting = m.Chatting }));

// Try the model directly: curl -X POST localhost:5000/api/check -H "content-type: application/json" -d '{"text":"hi there"}'
app.MapPost("/api/check", (CheckRequest request, SafetyFilter safety) =>
    string.IsNullOrWhiteSpace(request.Text) || request.Text.Length > ChatHub.MaxLength
        ? Results.BadRequest(new { error = $"text must be 1 to {ChatHub.MaxLength} characters" })
        : Results.Ok(safety.Check(request.Text)));

app.Run();

public sealed record CheckRequest(string Text);

/// <summary>Lets the integration tests start the app in memory.</summary>
public partial class Program { }
