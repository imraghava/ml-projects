using JobPilot.Core;

namespace JobPilot.Tests;

public class SalaryTests
{
    [Theory]
    [InlineData("$105,000 - $125,000 per year. On-site.", 105000, 125000, "year")]
    [InlineData("Full-time, remote. $80k-$95k.", 80000, 95000, "year")]
    [InlineData("CompTIA A+ preferred. $22-$26/hour.", 22, 26, "hour")]
    [InlineData("Evening shift. $16.50/hour.", 16.5, 16.5, "hour")]
    [InlineData("OTE $140k", 140000, 140000, "year")]
    [InlineData("Pay: $30 to $40 per hour", 30, 40, "hour")]
    [InlineData("$4,500 a month", 4500, 4500, "month")]
    [InlineData("$0.65 per mile, sign-on bonus", 0.65, 0.65, "mile")]
    public void Finds_pay(string text, double min, double max, string period)
    {
        var s = PostingParser.FindSalary(text);
        Assert.NotNull(s);
        Assert.Equal(min, s.Min, 3);
        Assert.Equal(max, s.Max, 3);
        Assert.Equal(period, s.Period);
    }

    [Fact]
    public void Estimates_yearly_pay_from_hourly() => Assert.Equal(45760, PostingParser.FindSalary("$22/hour")!.AnnualMin);

    [Theory]
    [InlineData("Manage a $2M budget and report to the CMO.")]
    [InlineData("A $5 billion company.")]
    [InlineData("No pay mentioned here.")]
    public void Ignores_money_that_is_not_pay(string text) => Assert.Null(PostingParser.FindSalary(text));
}

public class PostingRuleTests
{
    [Theory]
    [InlineData("Hybrid, 3 days a week in our Boston office.", "Hybrid")]
    [InlineData("Full-time, remote within the US.", "Remote")]
    [InlineData("On-site in Dallas, TX.", "On-site")]
    [InlineData("This is not a remote position.", "On-site")]
    [InlineData("Great team and benefits.", null)]
    public void Work_mode(string text, string? expected) => Assert.Equal(expected, PostingParser.FindWorkMode(text));

    [Theory]
    [InlineData("Contract, remote.", "Contract")]
    [InlineData("Part-time, 25 hours per week.", "Part-time")]
    [InlineData("Seasonal, full-time.", "Seasonal")]
    [InlineData("Full-time with benefits.", "Full-time")]
    [InlineData("Advise on contracts and governance.", null)]
    public void Employment_type(string text, string? expected) => Assert.Equal(expected, PostingParser.FindEmploymentType(text));

    [Theory]
    [InlineData("Senior Software Engineer", "Senior")]
    [InlineData("Marketing Director", "Director or above")]
    [InlineData("Operations Manager", "Manager")]
    [InlineData("Staff Accountant", null)]
    [InlineData("Staff Engineer", "Lead")]
    [InlineData("Junior Data Analyst", "Entry level")]
    [InlineData("Summer Intern - Finance", "Intern")]
    [InlineData("Registered Nurse", null)]
    public void Seniority_from_title(string title, string? expected) => Assert.Equal(expected, PostingParser.FindSeniority(title));

    [Theory]
    [InlineData("7+ years of experience, including 3 years managing managers.", 7)]
    [InlineData("2-4 years of FP&A experience", 2)]
    [InlineData("10 years in B2B marketing", 10)]
    [InlineData("Trips of 2-3 weeks at sea.", null)]
    public void Years_of_experience(string text, int? expected) => Assert.Equal(expected, PostingParser.FindYearsOfExperience(text));
}

public class SkillTests
{
    private static readonly SkillCatalog Catalog = new(ProjectPaths.Find(AppContext.BaseDirectory).Data("skills.csv"));

    [Fact]
    public void Finds_software_skills_with_symbols()
    {
        var skills = Catalog.Extract("Build backend services in C# and .NET on Azure, with SQL Server and Docker.");
        Assert.Equal(["C#", ".NET", "Docker", "Azure", "SQL Server"], skills);   // "SQL Server" claims its words, so plain "SQL" is not listed twice
    }

    [Fact]
    public void Longer_names_win_over_shorter_ones()
    {
        var skills = Catalog.Extract("MIG and TIG weld steel. AWS certification preferred.");
        Assert.Contains("AWS welding certification", skills);
        Assert.DoesNotContain("AWS", skills);
    }

    [Fact]
    public void Works_for_non_tech_jobs()
    {
        var skills = Catalog.Extract("Take vital signs, document in Epic. Active RN license and BLS certification required.");
        Assert.Equal(["Vital signs", "EHR/Epic", "RN license", "BLS/CPR"], skills);
    }

    [Fact]
    public void Does_not_match_inside_other_words() => Assert.Empty(Catalog.Extract("We are going to sharpen our excellence."));
}

public class TfIdfTests
{
    [Fact]
    public void Similar_titles_score_higher_than_different_ones()
    {
        var t = TfIdf.CharPieces(["Registered Nurse", "Truck Driver", "Software Engineer", "Nurse Practitioner"]);
        var query = t.Vector("Registered Nurse - Med/Surg");
        Assert.True(TfIdf.Cosine(query, t.Vector("Registered Nurse")) > TfIdf.Cosine(query, t.Vector("Truck Driver")));
        Assert.Equal(1f, TfIdf.Cosine(t.Vector("Truck Driver"), t.Vector("Truck Driver")), 4);
    }
}
