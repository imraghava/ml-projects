// Tests for the coach. A tiny runner (no test framework), so they also run with no internet: dotnet run
using InterviewCoach;

var tests = new List<(string name, Action body)>
{
    ("splits sentences but not 3.5 or Dr.", () =>
    {
        var s = Text.Sentences("I met Dr. Rao at 9.30 am. Sales went up 3.5 percent! Did it work? Yes.");
        Eq(4, s.Count);
        Eq("I met Dr. Rao at 9.30 am.", s[0]);
        Eq("Yes.", s[3]);
    }),
    ("a blank line ends a sentence; a wrapped line does not", () =>
    {
        var s = Text.Sentences("We had a problem with\nthe build\n\nI fixed it");
        Eq(2, s.Count);
        Eq("We had a problem with the build", s[0]);
    }),
    ("tokens: lower case, % and $ become words, apostrophes kept", () =>
    {
        Eq("i didn't save 20 percent dollars 5", string.Join(' ', Text.Tokens("I didn't save 20% ($5)")));
        True(Text.HasNumber(Text.Tokens("about twenty people")));
        True(!Text.HasNumber(Text.Tokens("a few people")));
    }),
    ("reads the labelled data files", () =>
    {
        var a = Data.Parse("# header without bar\n# x1 | demo\nS| One.\nA| Two.\n\n# x2 | demo\nR| Three.\n");
        Eq(2, a.Count);
        Eq("x1", a[0].Id);
        Eq(Part.A, a[0].Labels[1]);
        Eq("Three.", a[1].Sentences[0]);
        var test = Data.Load(Path.Combine(Root(), "data", "test_answers.txt"));
        Eq(30, test.Count);
        True(test.All(x => x.Sentences.Count == x.Labels.Count && x.Sentences.Count > 0));
    }),
    ("the generator is deterministic and never copies a hand-written sentence (of 4+ words)", () =>
    {
        var a = Generator.Make(300, 5);
        var b = Generator.Make(300, 5);
        Eq(string.Join("|", a.SelectMany(x => x.Sentences)), string.Join("|", b.SelectMany(x => x.Sentences)));
        var synth = new HashSet<string>(Generator.Make(4000, 20261217).SelectMany(x => x.Sentences));
        foreach (var file in new[] { "test_answers.txt", "dev_answers.txt" })
            foreach (var s in Data.Load(Path.Combine(Root(), "data", file)).SelectMany(x => x.Sentences))
                True(Text.WordCount(s) < 4 || !synth.Contains(s), $"hand-written sentence also generated: {s}");
    }),
    ("the model learns a toy problem", () =>
    {
        var toy = new List<Answer>();
        for (int i = 0; i < 40; i++)
            toy.Add(new Answer($"a{i}", new[] { "We had a problem.", "My job was to fix it.", "I fixed the code.", "Errors fell by 50 percent." },
                new[] { Part.S, Part.T, Part.A, Part.R }));
        var m = Model.Train(toy, 1e-4, 5, 1, minCount: 1);
        var (labels, _) = m.Decode(new[] { "We had a problem.", "My job was to fix it.", "I fixed the code.", "Errors fell by 50 percent." });
        Eq("S T A R", string.Join(' ', labels));
    }),
    ("Viterbi finds the best path (checked against trying every path)", () =>
    {
        var m = Model.Embedded();
        var sents = new[] { "Our team was behind.", "I was asked to help.", "I rewrote the plan.", "We shipped on time." };
        var (labels, probs) = m.Decode(sents);
        double Score(int[] path)
        {
            double s = m.SeqWeight * m.Trans[Parts.Count, path[0]] + Math.Log(probs[0][path[0]] + 1e-12);
            for (int i = 1; i < path.Length; i++) s += m.SeqWeight * m.Trans[path[i - 1], path[i]] + Math.Log(probs[i][path[i]] + 1e-12);
            return s;
        }
        double best = double.NegativeInfinity;
        int[] bestPath = Array.Empty<int>();
        for (int code = 0; code < 625; code++)
        {
            var p = new[] { code % 5, code / 5 % 5, code / 25 % 5, code / 125 % 5 };
            double s = Score(p);
            if (s > best) { best = s; bestPath = p; }
        }
        Eq(string.Join(' ', bestPath.Select(x => (Part)x)), string.Join(' ', labels));
    }),
    ("the model file survives save and load", () =>
    {
        var m = Model.Embedded();
        var m2 = Model.Load(m.Save());
        var s = "As a result, complaints dropped by 30 percent.";
        var p1 = m.Probabilities(s, 3, 4);
        var p2 = m2.Probabilities(s, 3, 4);
        for (int k = 0; k < Parts.Count; k++) True(Math.Abs(p1[k] - p2[k]) < 1e-6);
    }),
    ("the shipped model labels a clear answer correctly", () =>
    {
        var r = Coach.Default().Analyze(
            "Last spring our website kept crashing during sales. My job was to make it stable. " +
            "I added monitoring to every server. Then I moved image resizing to a background queue. " +
            "As a result, crashes dropped by 90 percent.");
        Eq("S T A A R", string.Join(' ', r.Sentences.Select(s => s.Part)));
        True(r.Score >= 80, $"score {r.Score}");
    }),
    ("the coach notices a missing result and \"we\" instead of \"I\"", () =>
    {
        var r = Coach.Default().Analyze(
            "At my last job the reports were always late. I was asked to speed them up. " +
            "We met with the finance team. We changed the process together and we automated the exports.");
        True(!r.Has(Part.R), "should find no result");
        True(r.Tips.Any(t => t.Contains("result")), "tip about the result");
        True(r.Tips.Any(t => t.Contains("\"we\"")), "tip about we");
    }),
    ("score is 0-100 and empty input is safe", () =>
    {
        var c = Coach.Default();
        var e = c.Analyze("   ");
        Eq(0, e.Sentences.Count);
        True(e.Score >= 0 && e.Score <= 100);
        foreach (var a in Data.Load(Path.Combine(Root(), "data", "test_answers.txt")))
        {
            var r = c.Analyze(string.Join(" ", a.Sentences));
            True(r.Score >= 0 && r.Score <= 100);
            Eq(a.Sentences.Count, r.Sentences.Count); // the splitter recovers the hand-made sentences
        }
    }),
};

int failed = 0;
foreach (var (name, body) in tests)
{
    try { body(); Console.WriteLine($"  ok    {name}"); }
    catch (Exception e) { failed++; Console.WriteLine($"  FAIL  {name}\n        {e.Message}"); }
}
Console.WriteLine($"{tests.Count - failed} of {tests.Count} tests passed");
return failed == 0 ? 0 : 1;

static void Eq<T>(T expected, T actual)
{
    if (!EqualityComparer<T>.Default.Equals(expected, actual)) throw new Exception($"expected {expected}, got {actual}");
}

static void True(bool cond, string? msg = null)
{
    if (!cond) throw new Exception(msg ?? "condition was false");
}

static string Root()
{
    var d = new DirectoryInfo(AppContext.BaseDirectory);
    while (d != null && !File.Exists(Path.Combine(d.FullName, "data", "test_answers.txt"))) d = d.Parent;
    return d?.FullName ?? throw new DirectoryNotFoundException("project root not found");
}
