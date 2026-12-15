namespace JobPilot.Core;

public sealed record FamilyGuess(string Code, string Name, float Confidence);

public sealed record FamilyResult(string Code, string Name, float Confidence, IReadOnlyList<FamilyGuess> Alternatives);

public sealed record Preparation(string Zone, string Name, string Education, string Experience);

public sealed record OccupationResult(string Code, string Title, float Similarity, string MatchedTitle, string Url, Preparation? Preparation);

public sealed record ResumeMatch(float Score, IReadOnlyList<string> Matched, IReadOnlyList<string> Missing);

/// <summary>Everything JobPilot learns from one job posting.</summary>
public sealed record JobAnalysis(
    FamilyResult? Family,
    OccupationResult? Occupation,
    string? Seniority,
    string? WorkMode,
    string? EmploymentType,
    int? YearsExperience,
    Salary? Salary,
    IReadOnlyList<string> Skills,
    ResumeMatch? Match);

/// <summary>Combines the ML.NET family model, the O*NET occupation lookup and the posting rules.</summary>
public sealed class JobAnalyzer
{
    public const int MaxLength = 20_000;

    private readonly FamilyModel _model;
    private readonly OccupationFinder _finder;
    private readonly SkillCatalog _skills;
    private readonly Dictionary<string, string> _families;
    private readonly Dictionary<string, Occupation> _occupations;
    private readonly Dictionary<string, JobZone> _zones;

    public JobAnalyzer(FamilyModel model, ProjectPaths paths)
    {
        _model = model;
        _families = paths.LoadFamilies();
        _occupations = paths.LoadOccupations();
        _zones = paths.LoadZones();
        _finder = new OccupationFinder(paths.LoadTraining(), _occupations);
        _skills = new SkillCatalog(paths.Data("skills.csv"));
    }

    public static JobAnalyzer LoadOrTrain(ProjectPaths paths, Action<string>? log = null) =>
        new(FamilyModel.LoadOrTrain(paths, log), paths);

    public JobAnalysis Analyze(string? title, string? posting, string? resume = null)
    {
        title = Clip(title);
        posting = Clip(posting);
        resume = Clip(resume);
        var all = $"{title}\n{posting}";

        FamilyResult? family = null;
        OccupationResult? occupation = null;
        if (all.Trim().Length > 0)
        {
            var ranked = _model.Predict(title, posting).OrderByDescending(p => p.Value).ToList();
            var guesses = ranked.Take(3).Select(p => new FamilyGuess(p.Key, _families.GetValueOrDefault(p.Key, p.Key), p.Value)).ToList();
            family = new FamilyResult(guesses[0].Code, guesses[0].Name, guesses[0].Confidence, guesses);

            // Search the top family, and the runner-up too when the model is unsure.
            List<string> search = ranked[0].Value >= 0.5f ? [ranked[0].Key] : ranked.Take(2).Select(r => r.Key).ToList();
            var match = _finder.Find(title.Length > 0 ? title : posting[..Math.Min(80, posting.Length)], posting, search);
            if (match is not null)
            {
                var occ = _occupations.GetValueOrDefault(match.Code);
                var zone = occ is not null && _zones.TryGetValue(occ.Zone, out var z) ? new Preparation(z.Zone, z.Name, z.Education, z.Experience) : null;
                occupation = new OccupationResult(match.Code, match.Title, match.Similarity, match.MatchedTitle,
                    $"https://www.onetonline.org/link/summary/{match.Code}", zone);
            }
        }

        var skills = _skills.Extract(all);
        ResumeMatch? fit = null;
        if (resume.Trim().Length > 0 && skills.Count > 0)
        {
            var have = _skills.Extract(resume).ToHashSet();
            var matched = skills.Where(have.Contains).ToList();
            fit = new ResumeMatch((float)matched.Count / skills.Count, matched, skills.Where(s => !have.Contains(s)).ToList());
        }

        return new JobAnalysis(family, occupation, PostingParser.FindSeniority(title), PostingParser.FindWorkMode(all),
            PostingParser.FindEmploymentType(all), PostingParser.FindYearsOfExperience(posting), PostingParser.FindSalary(all),
            skills, fit);
    }

    private static string Clip(string? text)
    {
        text = (text ?? "").Trim();
        return text.Length > MaxLength ? text[..MaxLength] : text;
    }
}
