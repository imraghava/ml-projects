namespace InterviewCoach;

/// <summary>One interview answer: its sentences and (for labelled data) the part each sentence plays.</summary>
public sealed record Answer(string Id, IReadOnlyList<string> Sentences, IReadOnlyList<Part> Labels);

public static class Data
{
    /// <summary>Reads the hand-labelled format: "# t01 | ..." starts an answer, "A| text" is a labelled sentence.</summary>
    public static List<Answer> Parse(string text)
    {
        var answers = new List<Answer>();
        string? id = null;
        var sents = new List<string>();
        var labels = new List<Part>();
        void Close()
        {
            if (id != null && sents.Count > 0) answers.Add(new Answer(id, sents.ToList(), labels.ToList()));
            sents.Clear();
            labels.Clear();
        }
        foreach (var raw in text.Replace("\r", "").Split('\n'))
        {
            string line = raw.Trim();
            if (line.Length == 0) continue;
            if (line.StartsWith('#'))
            {
                string head = line.TrimStart('#').Trim();
                // only "# id | note" lines open an answer; other comment lines are skipped
                int bar = head.IndexOf('|');
                if (bar > 0 && !head[..bar].Trim().Contains(' ')) { Close(); id = head[..bar].Trim(); }
                continue;
            }
            int sep = line.IndexOf('|');
            if (sep != 1) throw new FormatException($"bad line: {line}");
            labels.Add(Parts.Parse(line[..1]));
            sents.Add(line[(sep + 1)..].Trim());
        }
        Close();
        return answers;
    }

    public static List<Answer> Load(string path) => Parse(File.ReadAllText(path));
}
