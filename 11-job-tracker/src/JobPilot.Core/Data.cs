namespace JobPilot.Core;

/// <summary>Reads the CSV files in data/: every field is quoted and no field contains a double quote.</summary>
public static class Csv
{
    public static IEnumerable<string[]> Read(string path)
    {
        foreach (var line in File.ReadLines(path).Skip(1))
        {
            if (line.Length >= 2) yield return line[1..^1].Split("\",\"");
        }
    }
}

/// <summary>One row of data/training.csv: an O*NET job title, task statement or description.</summary>
public sealed record TrainingRow(string Text, string Family, string Zone, string Code, string Kind, bool Ambiguous);

/// <summary>One hand-written job posting from data/postings_probe.csv (used only for evaluation).</summary>
/// <param name="Occupations">Accepted O*NET-SOC code prefixes, e.g. "51-4041|51-9161".</param>
public sealed record ProbePosting(string Title, string Posting, string Family, string Occupations);

public sealed record Occupation(string Code, string Title, string Family, string Zone, string Description);

public sealed record JobZone(string Zone, string Name, string Education, string Experience);

/// <summary>Where the data and model files live.</summary>
public sealed class ProjectPaths(string root)
{
    public string Root { get; } = Path.GetFullPath(root);
    public string Data(string file) => Path.Combine(Root, "data", file);
    public string Model => Path.Combine(Root, "models", "job-family.zip");

    /// <summary>Walks up from <paramref name="start"/> to the folder holding data/training.csv.</summary>
    public static ProjectPaths Find(string start)
    {
        for (var dir = new DirectoryInfo(Path.GetFullPath(start)); dir is not null; dir = dir.Parent)
        {
            if (File.Exists(Path.Combine(dir.FullName, "data", "training.csv"))) return new ProjectPaths(dir.FullName);
        }
        throw new DirectoryNotFoundException($"Could not find data/training.csv above {start}. Run `python data/prepare_data.py` first.");
    }

    public List<TrainingRow> LoadTraining() =>
        Csv.Read(Data("training.csv")).Select(f => new TrainingRow(f[0], f[1], f[2], f[3], f[4], f[5] == "1")).ToList();

    public List<ProbePosting> LoadProbe() =>
        Csv.Read(Data("postings_probe.csv")).Select(f => new ProbePosting(f[0], f[1], f[2], f[3])).ToList();

    public Dictionary<string, string> LoadFamilies() =>
        Csv.Read(Data("families.csv")).ToDictionary(f => f[0], f => f[1]);

    public Dictionary<string, JobZone> LoadZones() =>
        Csv.Read(Data("job_zones.csv")).ToDictionary(f => f[0], f => new JobZone(f[0], f[1], f[2], f[3]));

    public Dictionary<string, Occupation> LoadOccupations() =>
        Csv.Read(Data("occupations.csv")).ToDictionary(f => f[0], f => new Occupation(f[0], f[1], f[2], f[3], f[4]));
}
