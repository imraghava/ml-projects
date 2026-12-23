namespace InterviewCoach;

public sealed record SentenceView(string Text, Part Part, double Confidence, IReadOnlyList<string> Why);

public sealed record Check(string Name, int Points, int Max, string? Tip);

public sealed record Report(
    IReadOnlyList<SentenceView> Sentences,
    int Score,
    IReadOnlyList<Check> Checks,
    IReadOnlyDictionary<Part, int> WordsPerPart,
    int Words)
{
    public IEnumerable<string> Tips => Checks.Where(c => c.Tip != null).Select(c => c.Tip!);
    public bool Has(Part p) => Sentences.Any(s => s.Part == p);
}

/// <summary>Turns an answer into labelled sentences, a STAR score out of 100 and tips.</summary>
public sealed class Coach
{
    readonly Model model;
    public Coach(Model model) { this.model = model; }
    public static Coach Default() => new(Model.Embedded());

    public Report Analyze(string answer)
    {
        var sents = Text.Sentences(answer);
        var (labels, probs) = model.Decode(sents);
        var views = new List<SentenceView>();
        for (int i = 0; i < sents.Count; i++)
            views.Add(new SentenceView(sents[i], labels[i], probs[i][(int)labels[i]], model.Why(sents[i], i, sents.Count, labels[i])));
        return Score(views);
    }

    /// <summary>The score only looks at the labels, so it can also be checked against hand labels.</summary>
    public static Report Score(IReadOnlyList<SentenceView> views)
    {
        var words = new Dictionary<Part, int>();
        foreach (Part p in Enum.GetValues<Part>()) words[p] = 0;
        foreach (var v in views) words[v.Part] += Text.WordCount(v.Text);
        int total = words.Values.Sum();
        int star = total - words[Part.O];
        var checks = new List<Check>();
        bool Has(Part p) => views.Any(v => v.Part == p);

        checks.Add(new("Situation", Has(Part.S) ? 15 : 0, 15,
            Has(Part.S) ? null : "Set the scene in one or two sentences: where you were and what was going wrong."));
        checks.Add(new("Task", Has(Part.T) ? 10 : 0, 10,
            Has(Part.T) ? null : "Say what YOU were responsible for: \"My job was to...\" or \"I was asked to...\"."));
        checks.Add(new("Action", Has(Part.A) ? 20 : 0, 20,
            Has(Part.A) ? null : "Add what you actually did, step by step. This is the part interviewers care about most."));
        checks.Add(new("Result", Has(Part.R) ? 20 : 0, 20,
            Has(Part.R) ? null : "Finish with the result: what changed because of what you did?"));

        // the Action part should carry the most weight: aim for at least 40% of the STAR words
        double actionShare = star == 0 ? 0 : (double)words[Part.A] / star;
        int balance = (int)Math.Round(10 * Math.Min(1, actionShare / 0.4));
        checks.Add(new("Enough on actions", balance, 10,
            !Has(Part.A) || actionShare >= 0.4 ? null : $"Only {actionShare * 100:0}% of your answer is about actions. Spend less time on the background and more on what you did."));

        // a number makes a result concrete
        bool resultHasNumber = views.Where(v => v.Part == Part.R).Any(v => Text.HasNumber(Text.Tokens(v.Text)));
        checks.Add(new("Measured result", resultHasNumber ? 10 : 0, 10,
            !Has(Part.R) || resultHasNumber ? null : "Put a number on the result if you can: a percentage, time saved, money, people helped."));

        // "I" in the actions, not only "we"
        int iCount = 0, weCount = 0;
        foreach (var v in views.Where(v => v.Part == Part.A))
        {
            var t = Text.Tokens(v.Text);
            iCount += t.Count(x => x == "i" || x == "my" || x == "me");
            weCount += t.Count(x => x == "we" || x == "our" || x == "us");
        }
        bool ownership = Has(Part.A) && iCount >= weCount;
        checks.Add(new("Says what you did", ownership ? 5 : 0, 5,
            !Has(Part.A) || ownership ? null : "Your actions say \"we\" more than \"I\". Interviewers want to know what you did yourself."));

        // order: situation/task before actions, result after the first action
        int firstA = IndexOf(views, Part.A), lastS = LastIndexOf(views, Part.S), firstR = IndexOf(views, Part.R);
        bool ordered = firstA < 0 || ((lastS < 0 || lastS < firstA) && (firstR < 0 || firstR > firstA));
        checks.Add(new("In order", ordered ? 5 : 0, 5,
            ordered ? null : "Tell it in order: situation, task, what you did, then the result."));

        // length: roughly one to two minutes spoken (about 120-330 words)
        int lengthPts = total >= 80 && total <= 350 ? 5 : total >= 50 ? 3 : 0;
        string? lengthTip = total < 80 ? $"At {total} words this is short. A good answer takes one to two minutes: about 150-300 words."
            : total > 350 ? $"At {total} words this may run over two minutes. Trim the background." : null;
        checks.Add(new("Length", lengthPts, 5, lengthTip));

        int score = checks.Sum(c => c.Points);
        return new Report(views, score, checks, words, total);
    }

    static int IndexOf(IReadOnlyList<SentenceView> v, Part p) { for (int i = 0; i < v.Count; i++) if (v[i].Part == p) return i; return -1; }
    static int LastIndexOf(IReadOnlyList<SentenceView> v, Part p) { for (int i = v.Count - 1; i >= 0; i--) if (v[i].Part == p) return i; return -1; }
}
