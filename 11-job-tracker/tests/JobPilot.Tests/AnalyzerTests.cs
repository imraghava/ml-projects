using System.Net.Http.Json;
using System.Text.Json;
using JobPilot.Core;
using Microsoft.AspNetCore.Mvc.Testing;

namespace JobPilot.Tests;

/// <summary>Loads the real model once (or trains it, the first time) for every test that needs it.</summary>
public sealed class AnalyzerFixture
{
    public JobAnalyzer Analyzer { get; } = JobAnalyzer.LoadOrTrain(ProjectPaths.Find(AppContext.BaseDirectory));
}

public class AnalyzerTests(AnalyzerFixture fixture) : IClassFixture<AnalyzerFixture>
{
    [Theory]
    [InlineData("Registered Nurse", "Provide direct patient care on a med/surg unit. Active RN license required.", "29", "29-1141")]
    [InlineData("CDL-A Truck Driver", "Drive regional routes and deliver freight. Class A CDL required.", "53", "53-3032")]
    [InlineData("Paralegal", "Draft pleadings and organize discovery for a litigation team.", "23", "23-2011")]
    [InlineData("Software Developer", "Build web applications in C# and JavaScript.", "15", "15-1252")]
    public void Finds_the_family_and_the_occupation(string title, string posting, string family, string occupation)
    {
        var a = fixture.Analyzer.Analyze(title, posting);
        Assert.Equal(family, a.Family!.Code);
        Assert.StartsWith(occupation, a.Occupation!.Code);
        Assert.NotNull(a.Occupation.Preparation);
        Assert.StartsWith("https://www.onetonline.org/link/summary/", a.Occupation.Url);
    }

    [Fact]
    public void Family_probabilities_are_ranked()
    {
        var f = fixture.Analyzer.Analyze("Barista", "")!.Family!;
        Assert.Equal(3, f.Alternatives.Count);
        Assert.True(f.Alternatives[0].Confidence >= f.Alternatives[1].Confidence);
        Assert.Equal(f.Code, f.Alternatives[0].Code);
    }

    [Fact]
    public void Compares_the_posting_with_a_resume()
    {
        var a = fixture.Analyzer.Analyze("Backend Engineer", "Requires C#, SQL and Kubernetes.", "I write C# and SQL every day.");
        Assert.Equal(["SQL", "C#"], a.Match!.Matched);
        Assert.Equal(["Kubernetes"], a.Match.Missing);
        Assert.Equal(2f / 3, a.Match.Score, 3);
    }

    [Fact]
    public void Reads_the_practical_details()
    {
        var a = fixture.Analyzer.Analyze("Senior Data Scientist", "Hybrid in Seattle. 5+ years of experience. $150,000 - $180,000 per year. Full-time.");
        Assert.Equal("Senior", a.Seniority);
        Assert.Equal("Hybrid", a.WorkMode);
        Assert.Equal("Full-time", a.EmploymentType);
        Assert.Equal(5, a.YearsExperience);
        Assert.Equal(150000, a.Salary!.Min);
    }

    [Fact]
    public void Empty_input_gives_an_empty_analysis()
    {
        var a = fixture.Analyzer.Analyze("", "");
        Assert.Null(a.Family);
        Assert.Empty(a.Skills);
    }
}

public class ApiTests(WebApplicationFactory<Program> factory) : IClassFixture<WebApplicationFactory<Program>>
{
    [Fact]
    public async Task Analyze_endpoint_returns_the_analysis_as_json()
    {
        var client = factory.CreateClient();
        var response = await client.PostAsJsonAsync("/api/analyze", new { title = "Line Cook", posting = "Cook on the grill. $17-$20 per hour." });
        response.EnsureSuccessStatusCode();
        var json = JsonDocument.Parse(await response.Content.ReadAsStringAsync()).RootElement;
        Assert.Equal("35", json.GetProperty("family").GetProperty("code").GetString());
        Assert.Equal("hour", json.GetProperty("salary").GetProperty("period").GetString());
    }

    [Fact]
    public async Task Empty_request_is_rejected()
    {
        var response = await factory.CreateClient().PostAsJsonAsync("/api/analyze", new { title = "" });
        Assert.Equal(System.Net.HttpStatusCode.BadRequest, response.StatusCode);
    }

    [Fact]
    public async Task Serves_the_tracker_page()
    {
        var html = await factory.CreateClient().GetStringAsync("/");
        Assert.Contains("JobPilot", html);
    }
}
