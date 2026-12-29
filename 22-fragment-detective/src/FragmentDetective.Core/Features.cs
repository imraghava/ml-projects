namespace FragmentDetective;

/// <summary>
/// Turns one 512-byte block into numbers the model can learn from. Byte-frequency features are the classic approach
/// in the file-fragment classification literature: compressed data (JPEG, ZIP, PNG) looks nearly random, text is
/// concentrated in printable characters, audio and bitmaps change smoothly from byte to byte, and executables are
/// full of zero bytes and short instruction patterns.
/// </summary>
public static class Features
{
    public const int BlockSize = 512;
    public const int HistogramSize = 256;
    public static readonly string[] ExtraNames =
    [
        "entropy", "mean", "std", "printable", "zero", "high", "distinct", "longest_run", "mean_abs_diff",
        "ff00_pairs", "bigram_entropy", "newline", "markup", "json_punct", "digits", "space", "even_zero", "odd_zero",
    ];
    /// <summary>256 byte frequencies plus the 18 extra measures above.</summary>
    public const int Count = HistogramSize + 18;

    public static float[] Compute(ReadOnlySpan<byte> block)
    {
        int n = block.Length;
        var f = new float[Count];
        if (n == 0) return f;
        Span<int> hist = stackalloc int[256];
        long sum = 0;
        int run = 1, longest = 1, ff00 = 0, newline = 0, markup = 0, punct = 0, digits = 0, space = 0, evenZero = 0, oddZero = 0;
        long absDiff = 0;
        var bigrams = new Dictionary<int, int>();
        for (int i = 0; i < n; i++)
        {
            byte b = block[i];
            hist[b]++;
            sum += b;
            if (b == 10) newline++;
            if (b == (byte)'<' || b == (byte)'>' || b == (byte)'/' || b == (byte)'=') markup++;
            if (b == (byte)'{' || b == (byte)'}' || b == (byte)'"' || b == (byte)':' || b == (byte)'[' || b == (byte)']' || b == (byte)',') punct++;
            if (b >= (byte)'0' && b <= (byte)'9') digits++;
            if (b == 32) space++;
            if (b == 0) { if (i % 2 == 0) evenZero++; else oddZero++; }
            if (i > 0)
            {
                byte p = block[i - 1];
                absDiff += Math.Abs(b - p);
                if (p == 0xFF && b == 0x00) ff00++;
                if (b == p) { run++; if (run > longest) longest = run; } else run = 1;
                int key = (p << 8) | b;
                bigrams[key] = bigrams.TryGetValue(key, out var c) ? c + 1 : 1;
            }
        }
        double mean = (double)sum / n, var = 0, entropy = 0;
        int distinct = 0, printable = 0, high = 0;
        for (int v = 0; v < 256; v++)
        {
            int c = hist[v];
            f[v] = (float)c / n;
            if (c == 0) continue;
            distinct++;
            double p = (double)c / n;
            entropy -= p * Math.Log2(p);
            var += c * (v - mean) * (v - mean);
            if ((v >= 32 && v < 127) || v == 9 || v == 10 || v == 13) printable += c;
            if (v >= 128) high += c;
        }
        double bigramEntropy = 0;
        foreach (var c in bigrams.Values) { double p = (double)c / (n - 1); bigramEntropy -= p * Math.Log2(p); }
        int k = HistogramSize;
        f[k++] = (float)(entropy / 8);
        f[k++] = (float)(mean / 255);
        f[k++] = (float)(Math.Sqrt(var / n) / 128);
        f[k++] = (float)printable / n;
        f[k++] = (float)hist[0] / n;
        f[k++] = (float)high / n;
        f[k++] = distinct / 256f;
        f[k++] = (float)longest / n;
        f[k++] = (float)(n > 1 ? absDiff / (double)(n - 1) / 255 : 0);
        f[k++] = ff00 / 16f;
        f[k++] = (float)(bigramEntropy / 16);
        f[k++] = (float)newline / n;
        f[k++] = (float)markup / n;
        f[k++] = (float)punct / n;
        f[k++] = (float)digits / n;
        f[k++] = (float)space / n;
        f[k++] = (float)evenZero / n * 2;
        f[k++] = (float)oddZero / n * 2;
        return f;
    }

    public static double Entropy(ReadOnlySpan<byte> block) => Compute(block)[HistogramSize] * 8.0;
}
