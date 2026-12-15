using System.Text.RegularExpressions;

namespace JobPilot.Core;

public sealed record Skill(string Name, string Category);

/// <summary>
/// Finds skills, tools and certifications in text, from a hand-curated list (data/skills.csv) that
/// covers many kinds of work: software, healthcare, trades, driving, retail, teaching and more.
/// Longer names win: "AWS certification" (welding) is matched before "AWS" (cloud) can claim the same words.
/// </summary>
public sealed class SkillCatalog
{
    private readonly List<(Skill Skill, Regex Pattern, int Length)> _aliases;

    public IReadOnlyList<Skill> Skills { get; }

    public SkillCatalog(string csvPath)
    {
        var skills = new List<Skill>();
        _aliases = [];
        foreach (var f in Csv.Read(csvPath))
        {
            var skill = new Skill(f[0], f[2]);
            skills.Add(skill);
            foreach (var alias in f[1].Split('|', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries))
            {
                // Word boundaries that also work for names like "C#", "C++" and ".NET".
                var pattern = new Regex($@"(?<![\w+#.]){Regex.Escape(alias)}(?![\w+#])", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
                _aliases.Add((skill, pattern, alias.Length));
            }
        }
        _aliases.Sort((a, b) => b.Length.CompareTo(a.Length));
        Skills = skills;
    }

    /// <summary>The skills mentioned in <paramref name="text"/>, in the order of the catalog.</summary>
    public List<string> Extract(string text)
    {
        if (string.IsNullOrWhiteSpace(text)) return [];
        var taken = new bool[text.Length];
        var found = new HashSet<string>();
        foreach (var (skill, pattern, _) in _aliases)
        {
            foreach (Match m in pattern.Matches(text))
            {
                if (Enumerable.Range(m.Index, m.Length).Any(i => taken[i])) continue;
                for (var i = m.Index; i < m.Index + m.Length; i++) taken[i] = true;
                found.Add(skill.Name);
            }
        }
        return Skills.Where(s => found.Contains(s.Name)).Select(s => s.Name).ToList();
    }
}
