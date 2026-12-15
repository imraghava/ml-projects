using System.Globalization;
using System.Text.RegularExpressions;

namespace JobPilot.Core;

/// <summary>Pay found in a posting. Annual amounts are estimated for hourly, weekly and monthly pay.</summary>
public sealed record Salary(double Min, double Max, string Period, string Text, double? AnnualMin, double? AnnualMax);

/// <summary>
/// Reads the practical facts out of a job posting with simple rules: pay, remote or not,
/// full-time or not, seniority and years of experience. Rules are the right tool here:
/// these facts are written in a handful of predictable ways.
/// </summary>
public static partial class PostingParser
{
    private const string Amount = @"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?";

    [GeneratedRegex($@"\$\s?(?<a>{Amount})\s?(?<ak>[kK])?(?:\s*(?:-|–|—|to)\s*\$?\s?(?<b>{Amount})\s?(?<bk>[kK])?)?(?:\s*(?:/|per|an|a)\s*(?<p>hour|hr|year|yr|annum|month|mo|week|wk|mile)\b)?(?<y>\s*annually)?", RegexOptions.IgnoreCase)]
    private static partial Regex Money();

    [GeneratedRegex(@"\b(?:not|no|non)[- ]remote\b|\bnot a remote\b", RegexOptions.IgnoreCase)]
    private static partial Regex NotRemote();

    [GeneratedRegex(@"\bhybrid\b", RegexOptions.IgnoreCase)]
    private static partial Regex Hybrid();

    [GeneratedRegex(@"\bremote\b|\bwork from home\b|\bwfh\b", RegexOptions.IgnoreCase)]
    private static partial Regex Remote();

    [GeneratedRegex(@"\bon[- ]?site\b|\bin[- ]office\b|\bin[- ]person\b", RegexOptions.IgnoreCase)]
    private static partial Regex OnSite();

    [GeneratedRegex(@"(?<a>\d{1,2})\s*\+?\s*(?:(?:-|–|to)\s*(?<b>\d{1,2})\s*\+?\s*)?years?['’]?\s+(?:of|in|experience)", RegexOptions.IgnoreCase)]
    private static partial Regex Years();

    private static readonly (string Label, Regex Pattern)[] EmploymentTypes =
    [
        ("Internship", new(@"\binternships?\b|\bintern\b", RegexOptions.IgnoreCase)),
        ("Contract", new(@"\bcontract(?:or)?\b|\bfreelance\b|\b1099\b", RegexOptions.IgnoreCase)),
        ("Part-time", new(@"\bpart[- ]time\b", RegexOptions.IgnoreCase)),
        ("Seasonal", new(@"\bseasonal\b|\btemporary\b", RegexOptions.IgnoreCase)),
        ("Full-time", new(@"\bfull[- ]time\b", RegexOptions.IgnoreCase)),
    ];

    private static readonly (string Label, Regex Pattern)[] SeniorityLevels =
    [
        ("Director or above", new(@"\b(?:director|vp|vice president|chief|head of|cto|cfo|ceo|cmo|coo)\b", RegexOptions.IgnoreCase)),
        ("Manager", new(@"\b(?:manager|supervisor)\b", RegexOptions.IgnoreCase)),
        ("Lead", new(@"\b(?:lead|principal)\b|\bstaff (?:engineer|software|data|scientist)", RegexOptions.IgnoreCase)),
        ("Senior", new(@"\b(?:senior|sr)\b", RegexOptions.IgnoreCase)),
        ("Intern", new(@"\binterns?(?:hip)?\b", RegexOptions.IgnoreCase)),
        ("Entry level", new(@"\b(?:junior|jr|entry[- ]level|graduate|trainee|apprentice)\b", RegexOptions.IgnoreCase)),
    ];

    public static Salary? FindSalary(string text)
    {
        foreach (Match m in Money().Matches(text))
        {
            var after = text.AsSpan(m.Index + m.Length).TrimStart();
            if (IsLargeUnit(after)) continue;   // "$2M budget", "$5 billion company": not pay
            var min = Parse(m.Groups["a"].Value, m.Groups["ak"].Success || (m.Groups["bk"].Success && !m.Groups["b"].Value.Contains(',')));
            var max = m.Groups["b"].Success ? Parse(m.Groups["b"].Value, m.Groups["bk"].Success) : min;
            if (min <= 0 || max < min) continue;

            var period = m.Groups["p"].Success ? Normalise(m.Groups["p"].Value)
                : m.Groups["y"].Success ? "year"
                : max < 300 ? "hour" : max >= 10_000 ? "year" : null;
            if (period is null) continue;   // e.g. "$2M budget" or "$5,000 bonus" is not pay

            double? factor = period switch { "hour" => 2080, "week" => 52, "month" => 12, "year" => 1, _ => null };
            return new Salary(min, max, period, m.Value.Trim(), min * factor, max * factor);
        }
        return null;
    }

    private static bool IsLargeUnit(ReadOnlySpan<char> rest) =>
        rest.StartsWith("million", StringComparison.OrdinalIgnoreCase) || rest.StartsWith("billion", StringComparison.OrdinalIgnoreCase) ||
        (rest.Length > 0 && (rest[0] is 'M' or 'm' or 'B' or 'b') && (rest.Length == 1 || !char.IsLetter(rest[1])));

    private static double Parse(string value, bool thousands) =>
        double.Parse(value.Replace(",", ""), CultureInfo.InvariantCulture) * (thousands ? 1000 : 1);

    private static string Normalise(string period) => period.ToLowerInvariant() switch
    {
        "hr" or "hour" => "hour",
        "yr" or "year" or "annum" => "year",
        "mo" or "month" => "month",
        "wk" or "week" => "week",
        _ => "mile",
    };

    public static string? FindWorkMode(string text) =>
        NotRemote().IsMatch(text) ? "On-site"
        : Hybrid().IsMatch(text) ? "Hybrid"
        : Remote().IsMatch(text) ? "Remote"
        : OnSite().IsMatch(text) ? "On-site"
        : null;

    public static string? FindEmploymentType(string text) =>
        EmploymentTypes.FirstOrDefault(e => e.Pattern.IsMatch(text)).Label;

    /// <summary>Seniority comes from the job title only: postings mention "senior" staff and "managers" all the time.</summary>
    public static string? FindSeniority(string title) =>
        SeniorityLevels.FirstOrDefault(s => s.Pattern.IsMatch(title)).Label;

    public static int? FindYearsOfExperience(string text)
    {
        var m = Years().Match(text);
        return m.Success ? int.Parse(m.Groups["a"].Value, CultureInfo.InvariantCulture) : null;
    }
}
