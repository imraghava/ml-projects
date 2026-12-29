using FragmentDetective;

/// <summary>A disk-image-like mix of test blocks with known types, for the demo (blocks the model never trained on).</summary>
public sealed record Evidence(List<Fragment> Blocks)
{
    public static Evidence Build(List<Fragment> all)
    {
        // Two test files of each type, all three blocks of each, shuffled by file with a fixed seed: 84 blocks.
        var files = all.Where(f => f.Split == "test").GroupBy(f => f.Source).OrderBy(g => g.Key, StringComparer.Ordinal).ToList();
        var pick = FragmentData.Types.SelectMany(t => files.Where(g => g.First().Type == t).Take(2)).ToList();
        var rng = new Random(2026);
        var order = pick.OrderBy(_ => rng.Next()).SelectMany(g => g.OrderBy(f => f.Offset)).ToList();
        return new Evidence(order);
    }
}

public static class Scan
{
    public static object Run(Detector d, byte[] bytes, string name, int maxBlocks)
    {
        int total = (bytes.Length + Features.BlockSize - 1) / Features.BlockSize;
        int step = Math.Max(1, (int)Math.Ceiling(total / (double)maxBlocks));
        var idx = new List<int>();
        for (int i = 0; i < total; i += step) idx.Add(i);
        var blocks = idx.Select(i =>
        {
            int len = Math.Min(Features.BlockSize, bytes.Length - i * Features.BlockSize);
            return bytes.AsSpan(i * Features.BlockSize, len).ToArray();
        }).ToList();
        var guesses = d.PredictMany(blocks);
        var rows = idx.Select((blockNo, k) => new
        {
            block = blockNo, offset = (long)blockNo * Features.BlockSize, type = guesses[k].Type, confidence = Math.Round(guesses[k].Confidence, 3),
            top = guesses[k].Top.Select(t => new { type = t.Type, p = Math.Round(t.P, 3) }),
            entropy = Math.Round(Features.Entropy(blocks[k]), 3), partial = blocks[k].Length < Features.BlockSize,
            magic = Baselines.MagicBytes(blocks[k]),
        }).ToList();
        var counts = rows.GroupBy(r => r.type).Select(g => new { type = g.Key, name = FragmentData.Names[g.Key], blocks = g.Count() })
            .OrderByDescending(c => c.blocks).ThenBy(c => c.type, StringComparer.Ordinal).ToList();
        return new { file = Path.GetFileName(name), bytes = bytes.Length, blocks_total = total, blocks_scanned = rows.Count, step, counts, rows };
    }

    public static object RunEvidence(Detector d, Evidence e)
    {
        var guesses = d.PredictMany(e.Blocks.Select(b => b.Bytes).ToList());
        var rows = e.Blocks.Select((b, k) => new
        {
            block = k, actual = b.Type, type = guesses[k].Type, confidence = Math.Round(guesses[k].Confidence, 3),
            top = guesses[k].Top.Select(t => new { type = t.Type, p = Math.Round(t.P, 3) }),
            entropy = Math.Round(Features.Entropy(b.Bytes), 3), magic = Baselines.MagicBytes(b.Bytes), file = b.Source,
        }).ToList();
        int right = rows.Count(r => r.actual == r.type);
        int magicRight = rows.Count(r => r.actual == r.magic);
        return new { blocks = rows.Count, right, magic_right = magicRight, rows };
    }
}
