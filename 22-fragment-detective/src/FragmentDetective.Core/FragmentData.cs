using System.Globalization;

namespace FragmentDetective;

public sealed record Fragment(int Index, string Split, string Type, string Source, long FileSize, long Offset, byte[] Bytes);

/// <summary>Loads data/fragments.bin (512-byte blocks back to back) and data/fragments.csv (what each block is).</summary>
public static class FragmentData
{
    public static readonly string[] Types = ["jpg", "png", "gif", "bmp", "pdf", "zip", "gz", "wav", "elf", "txt", "html", "json", "csv", "xml"];

    public static readonly Dictionary<string, string> Names = new()
    {
        ["jpg"] = "JPEG photo", ["png"] = "PNG image", ["gif"] = "GIF image", ["bmp"] = "BMP bitmap", ["pdf"] = "PDF document",
        ["zip"] = "ZIP archive", ["gz"] = "Gzip file", ["wav"] = "WAV audio", ["elf"] = "Linux program (ELF)", ["txt"] = "Plain text",
        ["html"] = "Web page (HTML)", ["json"] = "JSON data", ["csv"] = "CSV table", ["xml"] = "XML data",
    };

    public static List<Fragment> Load(string dataDir)
    {
        var bytes = File.ReadAllBytes(Path.Combine(dataDir, "fragments.bin"));
        var list = new List<Fragment>();
        foreach (var line in File.ReadLines(Path.Combine(dataDir, "fragments.csv")).Skip(1))
        {
            if (string.IsNullOrWhiteSpace(line)) continue;
            var c = SplitCsv(line);
            int index = int.Parse(c[0], CultureInfo.InvariantCulture);
            var block = new byte[Features.BlockSize];
            Array.Copy(bytes, (long)index * Features.BlockSize, block, 0, Features.BlockSize);
            list.Add(new Fragment(index, c[1], c[2], c[3], long.Parse(c[4], CultureInfo.InvariantCulture), long.Parse(c[5], CultureInfo.InvariantCulture), block));
        }
        if ((long)list.Count * Features.BlockSize != bytes.Length)
            throw new InvalidDataException($"fragments.csv has {list.Count} rows but fragments.bin holds {bytes.Length / Features.BlockSize} blocks");
        return list;
    }

    static List<string> SplitCsv(string line)
    {
        var parts = new List<string>();
        var cur = new System.Text.StringBuilder();
        bool quoted = false;
        foreach (var ch in line)
        {
            if (ch == '"') quoted = !quoted;
            else if (ch == ',' && !quoted) { parts.Add(cur.ToString()); cur.Clear(); }
            else cur.Append(ch);
        }
        parts.Add(cur.ToString());
        return parts;
    }

    /// <summary>Walks up from a folder until it finds the one holding data/fragments.csv (the project root).</summary>
    public static string FindRoot(string start)
    {
        var env = Environment.GetEnvironmentVariable("FRAGMENT_ROOT");
        if (!string.IsNullOrEmpty(env)) return env;
        for (var d = new DirectoryInfo(start); d != null; d = d.Parent)
            if (File.Exists(Path.Combine(d.FullName, "data", "fragments.csv"))) return d.FullName;
        throw new DirectoryNotFoundException($"no data/fragments.csv above {start}");
    }
}
