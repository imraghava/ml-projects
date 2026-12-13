namespace StrangerChat.Safety;

/// <summary>The three things a chat message can be.</summary>
public static class Labels
{
    public const string Safe = "Safe";
    public const string Abusive = "Abusive";
    public const string Spam = "Spam";
    public static readonly string[] All = [Safe, Abusive, Spam];
}

/// <summary>One labelled message from data/messages.csv or data/chat_probe.csv.</summary>
public sealed record MessageRow(string Text, string Label, string Source);

/// <summary>What ML.NET reads: the text, its label (empty when predicting) and a training weight.</summary>
public sealed class MessageInput
{
    public string Text { get; set; } = "";
    public string Label { get; set; } = "";
    public float Weight { get; set; } = 1f;
}

/// <summary>What ML.NET returns: the most likely label and one probability per label.</summary>
public sealed class MessagePrediction
{
    public string PredictedLabel { get; set; } = "";
    public float[] Score { get; set; } = [];
}

public static class MessageData
{
    /// <summary>
    /// Reads a CSV written by data/prepare_data.py: every field is quoted and the text itself
    /// never contains a double quote or a line break, so a simple split is exact.
    /// </summary>
    public static List<MessageRow> Load(string path)
    {
        var rows = new List<MessageRow>();
        foreach (var line in File.ReadLines(path).Skip(1))
        {
            if (line.Length < 2) continue;
            var fields = line[1..^1].Split("\",\"");
            if (fields.Length < 2) continue;
            rows.Add(new MessageRow(fields[0], fields[1], fields.Length > 2 ? fields[2] : "probe"));
        }
        return rows;
    }

    /// <summary>Walks up from <paramref name="start"/> to the project folder (the one holding data/messages.csv).</summary>
    public static string FindProjectRoot(string start)
    {
        for (var dir = new DirectoryInfo(start); dir is not null; dir = dir.Parent)
        {
            if (File.Exists(Path.Combine(dir.FullName, "data", "messages.csv"))) return dir.FullName;
        }
        throw new DirectoryNotFoundException(
            $"Could not find data/messages.csv above {start}. Run `python data/prepare_data.py` first.");
    }
}
