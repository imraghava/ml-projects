namespace InterviewCoach;

/// <summary>
/// What the classifier sees for one sentence: its words and word pairs, how it opens, where it sits in the answer,
/// and a few cues (numbers, "I" vs "we"). Features are strings; the model maps the ones it knows to weights.
/// </summary>
public static class Features
{
    public static List<string> Of(string sentence, int index, int count)
    {
        var tok = Text.Tokens(sentence);
        var f = new List<string>(tok.Count * 2 + 12) { "bias" };
        foreach (var t in tok) f.Add("w:" + t);
        for (int i = 0; i + 1 < tok.Count; i++) f.Add("b:" + tok[i] + "_" + tok[i + 1]);
        if (tok.Count > 0) f.Add("f:" + tok[0]);
        if (tok.Count > 1) f.Add("f2:" + tok[0] + "_" + tok[1]);
        if (tok.Count > 2) f.Add("f3:" + tok[0] + "_" + tok[1] + "_" + tok[2]);

        // position in the answer: 5 buckets from the first sentence to the last
        double rel = count <= 1 ? 0.5 : (double)index / (count - 1);
        f.Add("pos:" + (int)Math.Round(rel * 4));
        if (index == 0) f.Add("first");
        if (index == count - 1) f.Add("last");
        if (count <= 3) f.Add("short_answer");

        if (Text.HasNumber(tok)) f.Add("has_number");
        if (tok.Contains("percent")) f.Add("has_percent");
        if (tok.Count <= 5) f.Add("short_sentence");
        if (tok.Contains("i")) f.Add("has_i");
        if (tok.Contains("we") || tok.Contains("our")) f.Add("has_we");
        if (tok.Any(t => t.Length > 4 && t.EndsWith("ed"))) f.Add("past_ed");
        return f;
    }

    /// <summary>A readable name for a feature, for the "why" shown next to each sentence.</summary>
    public static string Describe(string feature) => feature switch
    {
        "bias" => "",
        "first" => "first sentence",
        "last" => "last sentence",
        "short_answer" => "very short answer",
        "has_number" => "has a number",
        "has_percent" => "has a percentage",
        "short_sentence" => "short sentence",
        "has_i" => "says \"I\"",
        "has_we" => "says \"we\"",
        "past_ed" => "past-tense verb",
        _ when feature.StartsWith("pos:") => feature[4] switch
        {
            '0' => "near the start", '1' => "early on", '2' => "in the middle", '3' => "later on", _ => "near the end",
        },
        _ when feature.StartsWith("w:") => "\"" + feature[2..] + "\"",
        _ when feature.StartsWith("b:") => "\"" + feature[2..].Replace('_', ' ') + "\"",
        _ when feature.StartsWith("f:") => "starts with \"" + feature[2..] + "\"",
        _ when feature.StartsWith("f2:") => "starts with \"" + feature[3..].Replace('_', ' ') + "\"",
        _ when feature.StartsWith("f3:") => "starts with \"" + feature[3..].Replace('_', ' ') + "\"",
        _ => feature,
    };
}
