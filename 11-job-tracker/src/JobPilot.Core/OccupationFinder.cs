namespace JobPilot.Core;

/// <summary>A matched O*NET occupation.</summary>
/// <param name="Similarity">How close the job title is to one of the occupation's known titles (0 to 1).</param>
public sealed record OccupationMatch(string Code, string Title, float Similarity, string MatchedTitle);

/// <summary>
/// Finds the closest of O*NET's ~1,000 occupations. First, the job title is compared with the 59,000
/// titles O*NET lists (by character pieces, so "Registered Nurse - Med/Surg" still matches). Many titles
/// belong to several occupations ("Line Cook" is both a restaurant cook and a fast-food cook), so the
/// posting text is also compared with each candidate's official task list, and both scores are added.
/// </summary>
public sealed class OccupationFinder
{
    private sealed record TitleEntry(string Code, string Text, Dictionary<int, float> Vector);

    private readonly TfIdf _titles;
    private readonly TfIdf _tasks;
    private readonly Dictionary<string, List<TitleEntry>> _byFamily;
    private readonly Dictionary<string, Dictionary<int, float>> _taskVectors;
    private readonly Dictionary<string, Occupation> _occupations;
    private static readonly Dictionary<int, float> Empty = new();
    private static readonly List<TitleEntry> NoTitles = new();

    public const int Candidates = 25;
    public const float TaskWeight = 1.0f;

    public OccupationFinder(IReadOnlyList<TrainingRow> rows, Dictionary<string, Occupation> occupations)
    {
        _occupations = occupations;
        var titleRows = rows.Where(r => r.Kind is "occupation" or "title").ToList();
        _titles = TfIdf.CharPieces(titleRows.Select(r => r.Text));
        _byFamily = titleRows
            .GroupBy(r => r.Family)
            .ToDictionary(g => g.Key, g => g.Select(r => new TitleEntry(r.Code, r.Text, _titles.Vector(r.Text))).ToList());

        var docs = rows.Where(r => r.Kind is "task" or "description")
            .GroupBy(r => r.Code)
            .ToDictionary(g => g.Key, g => string.Join(" ", g.Select(r => r.Text)));
        _tasks = TfIdf.Words(docs.Values);
        _taskVectors = docs.ToDictionary(d => d.Key, d => _tasks.Vector(d.Value));
    }

    /// <summary>Searches the given families (normally the model's top one or two).</summary>
    public OccupationMatch? Find(string title, string posting, IEnumerable<string> families)
    {
        if (string.IsNullOrWhiteSpace(title)) return null;
        var query = _titles.Vector(title);
        var best = new Dictionary<string, (float Score, string Text)>();
        foreach (var entry in families.SelectMany(f => _byFamily.GetValueOrDefault(f) ?? NoTitles)
                     .Select(e => (Entry: e, Score: TfIdf.Cosine(query, e.Vector)))
                     .OrderByDescending(x => x.Score)
                     .Take(Candidates))
        {
            if (!best.TryGetValue(entry.Entry.Code, out var current) || entry.Score > current.Score)
                best[entry.Entry.Code] = (entry.Score, entry.Entry.Text);
        }
        if (best.Count == 0) return null;

        var context = _tasks.Vector($"{title} {posting}");
        var (code, (similarity, matched)) = best
            .OrderByDescending(b => b.Value.Score + TaskWeight * TfIdf.Cosine(context, _taskVectors.GetValueOrDefault(b.Key) ?? Empty))
            .ThenBy(b => b.Key, StringComparer.Ordinal)
            .First();
        return new OccupationMatch(code, _occupations.TryGetValue(code, out var o) ? o.Title : code, similarity, matched);
    }
}
