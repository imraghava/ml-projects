namespace InterviewCoach;

/// <summary>Simple ways to label sentences without learning, to compare the model against.</summary>
public static class Baselines
{
    /// <summary>Every sentence is an Action (the most common part).</summary>
    public static Part[] Majority(IReadOnlyList<string> s) => s.Select(_ => Part.A).ToArray();

    /// <summary>By position only: first quarter Situation, then Task, the middle Action, the last quarter Result.</summary>
    public static Part[] Position(IReadOnlyList<string> s)
    {
        int n = s.Count;
        var res = new Part[n];
        for (int i = 0; i < n; i++)
        {
            double rel = n <= 1 ? 0.5 : (double)i / (n - 1);
            res[i] = rel < 0.2 ? Part.S : rel < 0.35 ? Part.T : rel < 0.75 ? Part.A : Part.R;
        }
        return res;
    }

    static readonly string[] ResultCues = { "as a result", "result", "percent", "saved", "increased", "improved", "dropped", "fell", "went from", "went down", "went up", "learned", "in the end", "reduced", "doubled", "happy", "thanked" };
    static readonly string[] TaskCues = { "my job", "my goal", "my task", "my role", "i was asked", "asked me", "i needed to", "i had to", "responsible", "in charge", "the goal", "the task" };
    static readonly string[] OtherCues = { "great question", "good question", "let me think", "hope that", "that's the", "sure", "okay", "so yeah", "happy to", "anyway" };
    static readonly string[] SituationCues = { "i was working", "i was a", "at my", "when i", "we had", "last year", "there was", "our team", "our company" };

    /// <summary>Hand-written keyword rules (the kind of thing you'd write without ML), falling back to position.</summary>
    public static Part[] Keywords(IReadOnlyList<string> s)
    {
        var pos = Position(s);
        var res = new Part[s.Count];
        for (int i = 0; i < s.Count; i++)
        {
            string t = " " + string.Join(' ', Text.Tokens(s[i])) + " ";
            bool Any(string[] cues) => cues.Any(c => t.Contains(" " + c + " ") || t.Contains(" " + c));
            res[i] = Any(OtherCues) && t.Split(' ', StringSplitOptions.RemoveEmptyEntries).Length <= 8 ? Part.O
                : Any(ResultCues) || Text.HasNumber(Text.Tokens(s[i])) && i > s.Count / 2 ? Part.R
                : Any(TaskCues) ? Part.T
                : Any(SituationCues) && i < s.Count / 2 ? Part.S
                : t.StartsWith(" i ") ? Part.A
                : pos[i];
        }
        return res;
    }
}

/// <summary>Accuracy, per-part F1 and the confusion matrix.</summary>
public sealed class Scores
{
    public int[,] Confusion { get; } = new int[Parts.Count, Parts.Count];
    public int Total { get; private set; }

    public void Add(IReadOnlyList<Part> gold, IReadOnlyList<Part> pred)
    {
        for (int i = 0; i < gold.Count; i++) { Confusion[(int)gold[i], (int)pred[i]]++; Total++; }
    }

    public double Accuracy
    {
        get { int c = 0; for (int k = 0; k < Parts.Count; k++) c += Confusion[k, k]; return Total == 0 ? 0 : (double)c / Total; }
    }

    public double F1(Part p)
    {
        int k = (int)p, tp = Confusion[k, k], fp = 0, fn = 0;
        for (int j = 0; j < Parts.Count; j++) if (j != k) { fp += Confusion[j, k]; fn += Confusion[k, j]; }
        return tp == 0 ? 0 : 2.0 * tp / (2.0 * tp + fp + fn);
    }

    /// <summary>Average F1 over the four STAR parts (Other is left out: it is rare and not part of the score).</summary>
    public double MacroF1Star => (F1(Part.S) + F1(Part.T) + F1(Part.A) + F1(Part.R)) / 4;
}
