namespace FragmentDetective;

/// <summary>Two simple ways to guess a block's type, to compare the learned model against.</summary>
public static class Baselines
{
    /// <summary>
    /// What header-based tools such as the Unix `file` command do: look for a known "magic number" at the start.
    /// A block from the middle of a file almost never starts with one, so this mostly answers "unknown".
    /// </summary>
    public static string MagicBytes(ReadOnlySpan<byte> span)
    {
        var b = span.ToArray();
        bool Starts(params byte[] m) => b.Length >= m.Length && b.AsSpan(0, m.Length).SequenceEqual(m);
        bool StartsText(string s) => Starts(System.Text.Encoding.ASCII.GetBytes(s));
        if (Starts(0xFF, 0xD8, 0xFF)) return "jpg";
        if (Starts(0x89, 0x50, 0x4E, 0x47)) return "png";
        if (StartsText("GIF8")) return "gif";
        if (StartsText("BM")) return "bmp";
        if (StartsText("%PDF")) return "pdf";
        if (Starts(0x50, 0x4B, 0x03, 0x04)) return "zip";
        if (Starts(0x1F, 0x8B)) return "gz";
        if (StartsText("RIFF")) return "wav";
        if (Starts(0x7F, 0x45, 0x4C, 0x46)) return "elf";
        if (StartsText("<?xml")) return "xml";
        if (StartsText("<!DOCTYPE html") || StartsText("<html")) return "html";
        if (StartsText("{") || StartsText("[")) return "json";
        return "unknown";
    }

    /// <summary>
    /// A classic statistics rule: describe each block by its entropy, share of printable characters and mean byte,
    /// and answer the type whose training average is closest (nearest centroid, features scaled by their spread).
    /// </summary>
    public sealed class EntropyCentroid
    {
        readonly Dictionary<string, double[]> _centroids = new();
        readonly double[] _scale = new double[3];

        public static double[] Describe(ReadOnlySpan<byte> block)
        {
            var f = Features.Compute(block);
            int k = Features.HistogramSize;
            return [f[k], f[k + 3], f[k + 1]];
        }

        public EntropyCentroid(IEnumerable<(string Type, byte[] Bytes)> train)
        {
            var rows = train.Select(t => (t.Type, X: Describe(t.Bytes))).ToList();
            for (int j = 0; j < 3; j++)
            {
                double m = rows.Average(r => r.X[j]);
                _scale[j] = Math.Sqrt(rows.Average(r => (r.X[j] - m) * (r.X[j] - m))) + 1e-9;
            }
            foreach (var g in rows.GroupBy(r => r.Type))
                _centroids[g.Key] = Enumerable.Range(0, 3).Select(j => g.Average(r => r.X[j])).ToArray();
        }

        public string Predict(ReadOnlySpan<byte> block)
        {
            var x = Describe(block);
            string best = "";
            double bestD = double.MaxValue;
            foreach (var (type, c) in _centroids.OrderBy(kv => kv.Key, StringComparer.Ordinal))
            {
                double d = 0;
                for (int j = 0; j < 3; j++) d += Math.Pow((x[j] - c[j]) / _scale[j], 2);
                if (d < bestD) { bestD = d; best = type; }
            }
            return best;
        }
    }
}
