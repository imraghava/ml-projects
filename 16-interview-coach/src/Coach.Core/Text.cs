using System.Text;

namespace InterviewCoach;

/// <summary>The five sentence types. S, T, A, R are the STAR parts; O is anything else (filler, pleasantries).</summary>
public enum Part { S = 0, T = 1, A = 2, R = 3, O = 4 }

public static class Parts
{
    public const int Count = 5;
    public static readonly string[] Names = { "Situation", "Task", "Action", "Result", "Other" };
    public static Part Parse(string code) => code.Trim().ToUpperInvariant() switch
    {
        "S" => Part.S, "T" => Part.T, "A" => Part.A, "R" => Part.R, "O" => Part.O,
        _ => throw new FormatException($"unknown label '{code}'"),
    };
}

/// <summary>Splits an answer into sentences and sentences into lower-case word tokens.</summary>
public static class Text
{
    static readonly HashSet<string> Abbrev = new(StringComparer.OrdinalIgnoreCase)
        { "mr", "mrs", "ms", "dr", "prof", "inc", "ltd", "jr", "sr", "vs", "etc", "e.g", "i.e", "st", "co" };

    /// <summary>Sentence boundaries: . ! ? (and line breaks), but not inside numbers like 3.5 or after common abbreviations.</summary>
    public static List<string> Sentences(string answer)
    {
        var result = new List<string>();
        if (string.IsNullOrWhiteSpace(answer)) return result;
        var sb = new StringBuilder();
        string s = answer.Replace("\r", "");
        for (int i = 0; i < s.Length; i++)
        {
            char c = s[i];
            if (c == '\n')
            {
                // a blank line or a line break after a full stop ends a sentence; a single wrapped line does not
                bool blank = i + 1 < s.Length && s[i + 1] == '\n';
                if (blank || EndsSentence(sb)) { Flush(sb, result); continue; }
                sb.Append(' ');
                continue;
            }
            sb.Append(c);
            if (c is '.' or '!' or '?')
            {
                bool nextIsDigit = i + 1 < s.Length && char.IsDigit(s[i + 1]);
                if (c == '.' && (nextIsDigit || IsAbbrevBefore(sb))) continue;
                // swallow closing quotes and brackets that belong to this sentence
                while (i + 1 < s.Length && (s[i + 1] is '"' or '\'' or ')' or '”' or '’' or '!' or '?' or '.'))
                    sb.Append(s[++i]);
                if (i + 1 >= s.Length || char.IsWhiteSpace(s[i + 1])) Flush(sb, result);
            }
        }
        Flush(sb, result);
        return result;
    }

    static bool EndsSentence(StringBuilder sb)
    {
        for (int i = sb.Length - 1; i >= 0; i--)
        {
            if (char.IsWhiteSpace(sb[i])) continue;
            return sb[i] is '.' or '!' or '?';
        }
        return false;
    }

    static bool IsAbbrevBefore(StringBuilder sb)
    {
        int end = sb.Length - 1; // the '.'
        int start = end - 1;
        while (start >= 0 && (char.IsLetter(sb[start]) || sb[start] == '.')) start--;
        string word = sb.ToString(start + 1, end - start - 1);
        return word.Length > 0 && (Abbrev.Contains(word) || (word.Length == 1 && char.IsUpper(word[0])));
    }

    static void Flush(StringBuilder sb, List<string> result)
    {
        string t = sb.ToString().Trim();
        sb.Clear();
        if (t.Length == 0) return;
        if (t.Any(char.IsLetterOrDigit)) result.Add(t);
    }

    /// <summary>Lower-case words. Apostrophes stay inside words (didn't, team's); digits are kept as words.</summary>
    public static List<string> Tokens(string sentence)
    {
        var tokens = new List<string>();
        var sb = new StringBuilder();
        foreach (char raw in sentence)
        {
            char c = raw == '’' ? '\'' : char.ToLowerInvariant(raw);
            if (char.IsLetterOrDigit(c) || (c == '\'' && sb.Length > 0))
                sb.Append(c);
            else if (c == '%')
            {
                if (sb.Length > 0) { tokens.Add(sb.ToString()); sb.Clear(); }
                tokens.Add("percent");
            }
            else if (c == '$')
            {
                if (sb.Length > 0) { tokens.Add(sb.ToString()); sb.Clear(); }
                tokens.Add("dollars");
            }
            else if (sb.Length > 0) { tokens.Add(sb.ToString().TrimEnd('\'')); sb.Clear(); }
        }
        if (sb.Length > 0) tokens.Add(sb.ToString().TrimEnd('\''));
        tokens.RemoveAll(t => t.Length == 0);
        return tokens;
    }

    static readonly HashSet<string> NumberWords = new()
    {
        "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
        "fifteen", "twenty", "thirty", "forty", "fifty", "sixty", "hundred", "thousand", "million", "billion",
        "half", "double", "doubled", "tripled", "percent", "dollars", "quarter", "third",
    };

    public static bool HasNumber(IReadOnlyList<string> tokens) =>
        tokens.Any(t => t.Any(char.IsDigit) || NumberWords.Contains(t));

    public static int WordCount(string text) => Tokens(text).Count;
}
