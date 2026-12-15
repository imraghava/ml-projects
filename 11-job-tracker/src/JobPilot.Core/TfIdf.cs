using System.Text.RegularExpressions;

namespace JobPilot.Core;

/// <summary>
/// A small TF-IDF vectorizer for finding similar text: either character pieces of each word
/// ("nurse" → " nu", "nur", "urs", ...), which match spelling variants, or whole words.
/// Vectors are sparse (term id → weight) and L2-normalised, so a dot product is the cosine similarity.
/// </summary>
public sealed partial class TfIdf
{
    private readonly bool _chars;
    private readonly Dictionary<string, int> _vocab = new();
    private float[] _idf = [];

    private static readonly HashSet<string> StopWords =
    [
        "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "in", "into", "is", "it", "of", "on", "or",
        "such", "that", "the", "their", "this", "to", "with", "you", "your", "we", "our", "will", "all", "other",
    ];

    [GeneratedRegex(@"[a-z0-9+#]+")]
    private static partial Regex Word();

    private TfIdf(bool chars) => _chars = chars;

    public static TfIdf CharPieces(IEnumerable<string> documents) => Fit(new TfIdf(chars: true), documents);
    public static TfIdf Words(IEnumerable<string> documents) => Fit(new TfIdf(chars: false), documents);

    private static TfIdf Fit(TfIdf t, IEnumerable<string> documents)
    {
        var df = new Dictionary<string, int>();
        var n = 0;
        foreach (var doc in documents)
        {
            n++;
            foreach (var term in t.Terms(doc).Distinct()) df[term] = df.GetValueOrDefault(term) + 1;
        }
        t._idf = new float[df.Count];
        foreach (var (term, count) in df)
        {
            var id = t._vocab.Count;
            t._vocab[term] = id;
            t._idf[id] = (float)(Math.Log((1.0 + n) / (1.0 + count)) + 1.0);
        }
        return t;
    }

    private IEnumerable<string> Terms(string text)
    {
        foreach (Match m in Word().Matches(text.ToLowerInvariant()))
        {
            var w = m.Value;
            if (!_chars)
            {
                if (!StopWords.Contains(w)) yield return w;
                continue;
            }
            var padded = $" {w} ";
            for (var size = 3; size <= 4; size++)
                for (var i = 0; i + size <= padded.Length; i++) yield return padded.Substring(i, size);
        }
    }

    public Dictionary<int, float> Vector(string text)
    {
        var counts = new Dictionary<int, int>();
        foreach (var term in Terms(text))
            if (_vocab.TryGetValue(term, out var id)) counts[id] = counts.GetValueOrDefault(id) + 1;

        var v = new Dictionary<int, float>(counts.Count);
        double norm = 0;
        foreach (var (id, c) in counts)
        {
            var w = (float)((1 + Math.Log(c)) * _idf[id]);
            v[id] = w;
            norm += w * w;
        }
        if (norm > 0)
        {
            var scale = (float)(1 / Math.Sqrt(norm));
            foreach (var id in v.Keys.ToList()) v[id] *= scale;
        }
        return v;
    }

    public static float Cosine(Dictionary<int, float> a, Dictionary<int, float> b)
    {
        if (a.Count > b.Count) (a, b) = (b, a);
        float sum = 0;
        foreach (var (id, w) in a)
            if (b.TryGetValue(id, out var other)) sum += w * other;
        return sum;
    }
}
