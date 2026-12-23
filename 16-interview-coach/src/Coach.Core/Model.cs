using System.Globalization;
using System.Text;

namespace InterviewCoach;

/// <summary>
/// Multinomial logistic regression (softmax) over sparse string features, trained from scratch with
/// AdaGrad stochastic gradient descent and an L2 penalty. Plus a matrix of sentence-to-sentence transition
/// scores, so a whole answer can be decoded with Viterbi (STAR parts tend to come in order).
/// </summary>
public sealed class Model
{
    public Dictionary<string, int> Index { get; } = new();
    public List<string> Names { get; } = new();
    public float[] W { get; private set; } = Array.Empty<float>(); // [feature * Parts.Count + part]

    /// <summary>log P(next part | previous part); row Parts.Count is the start of an answer.</summary>
    public double[,] Trans { get; } = new double[Parts.Count + 1, Parts.Count];
    /// <summary>How much the transition scores count when decoding (0 = classify each sentence on its own).</summary>
    public double SeqWeight { get; set; } = 1.0;

    public static Model Train(IReadOnlyList<Answer> answers, double l2, int epochs, uint seed, int minCount = 2)
    {
        var m = new Model();
        // vocabulary: features seen at least minCount times
        var counts = new Dictionary<string, int>();
        var rows = new List<(List<string> f, int y)>();
        foreach (var a in answers)
            for (int i = 0; i < a.Sentences.Count; i++)
            {
                var f = Features.Of(a.Sentences[i], i, a.Sentences.Count);
                foreach (var x in f) counts[x] = counts.GetValueOrDefault(x) + 1;
                rows.Add((f, (int)a.Labels[i]));
            }
        foreach (var (name, c) in counts.OrderBy(kv => kv.Key, StringComparer.Ordinal))
            if (c >= minCount || name == "bias") { m.Index[name] = m.Names.Count; m.Names.Add(name); }

        int K = Parts.Count;
        m.W = new float[m.Names.Count * K];
        var g2 = new double[m.W.Length];
        var encoded = rows.Select(r => (ids: r.f.Where(m.Index.ContainsKey).Select(x => m.Index[x]).Distinct().ToArray(), r.y)).ToList();
        var rng = new Rng(seed);
        var order = Enumerable.Range(0, encoded.Count).ToList();
        const double lr = 0.5;
        var p = new double[K];
        for (int ep = 0; ep < epochs; ep++)
        {
            rng.Shuffle(order);
            foreach (int r in order)
            {
                var (ids, y) = encoded[r];
                m.Scores(ids, p);
                Softmax(p);
                foreach (int j in ids)
                    for (int k = 0; k < K; k++)
                    {
                        int w = j * K + k;
                        double g = p[k] - (k == y ? 1 : 0) + l2 * m.W[w];
                        g2[w] += g * g;
                        m.W[w] -= (float)(lr * g / (Math.Sqrt(g2[w]) + 1e-8));
                    }
            }
        }

        // transitions with add-one smoothing
        var tc = new double[K + 1, K];
        foreach (var a in answers)
        {
            int prev = K;
            foreach (var l in a.Labels) { tc[prev, (int)l]++; prev = (int)l; }
        }
        for (int i = 0; i <= K; i++)
        {
            double tot = 0;
            for (int k = 0; k < K; k++) tot += tc[i, k] + 1;
            for (int k = 0; k < K; k++) m.Trans[i, k] = Math.Log((tc[i, k] + 1) / tot);
        }
        return m;
    }

    void Scores(int[] ids, double[] s)
    {
        int K = Parts.Count;
        Array.Clear(s);
        foreach (int j in ids)
            for (int k = 0; k < K; k++) s[k] += W[j * K + k];
    }

    static void Softmax(double[] s)
    {
        double max = s.Max(), tot = 0;
        for (int k = 0; k < s.Length; k++) { s[k] = Math.Exp(s[k] - max); tot += s[k]; }
        for (int k = 0; k < s.Length; k++) s[k] /= tot;
    }

    int[] Ids(List<string> f) => f.Where(Index.ContainsKey).Select(x => Index[x]).Distinct().ToArray();

    /// <summary>Probability of each part for one sentence, on its own.</summary>
    public double[] Probabilities(string sentence, int index, int count)
    {
        var s = new double[Parts.Count];
        Scores(Ids(Features.Of(sentence, index, count)), s);
        Softmax(s);
        return s;
    }

    /// <summary>Labels every sentence of an answer: per-sentence probabilities combined with the transition scores (Viterbi).</summary>
    public (Part[] labels, double[][] probs) Decode(IReadOnlyList<string> sentences)
    {
        int n = sentences.Count, K = Parts.Count;
        var probs = new double[n][];
        for (int i = 0; i < n; i++) probs[i] = Probabilities(sentences[i], i, n);
        var labels = new Part[n];
        if (n == 0) return (labels, probs);
        var best = new double[n, K];
        var back = new int[n, K];
        for (int k = 0; k < K; k++) best[0, k] = Math.Log(probs[0][k] + 1e-12) + SeqWeight * Trans[K, k];
        for (int i = 1; i < n; i++)
            for (int k = 0; k < K; k++)
            {
                double top = double.NegativeInfinity;
                int arg = 0;
                for (int j = 0; j < K; j++)
                {
                    double v = best[i - 1, j] + SeqWeight * Trans[j, k];
                    if (v > top) { top = v; arg = j; }
                }
                best[i, k] = top + Math.Log(probs[i][k] + 1e-12);
                back[i, k] = arg;
            }
        int cur = 0;
        for (int k = 1; k < K; k++) if (best[n - 1, k] > best[n - 1, cur]) cur = k;
        for (int i = n - 1; i >= 0; i--) { labels[i] = (Part)cur; if (i > 0) cur = back[i, cur]; }
        return (labels, probs);
    }

    /// <summary>Labels each sentence independently (the most likely part), ignoring order.</summary>
    public Part[] ClassifyEach(IReadOnlyList<string> sentences)
    {
        var res = new Part[sentences.Count];
        for (int i = 0; i < sentences.Count; i++)
        {
            var p = Probabilities(sentences[i], i, sentences.Count);
            res[i] = (Part)Array.IndexOf(p, p.Max());
        }
        return res;
    }

    /// <summary>The features that pushed this sentence most towards the chosen part (vs the other parts on average).</summary>
    public List<string> Why(string sentence, int index, int count, Part part, int top = 3)
    {
        int K = Parts.Count, c = (int)part;
        return Features.Of(sentence, index, count)
            .Where(f => f != "bias" && Index.ContainsKey(f)).Distinct()
            .Select(f =>
            {
                int j = Index[f];
                double others = 0;
                for (int k = 0; k < K; k++) if (k != c) others += W[j * K + k];
                return (f, push: W[j * K + c] - others / (K - 1));
            })
            .Where(x => x.push > 0.3)
            .OrderByDescending(x => x.push).Take(top)
            .Select(x => Features.Describe(x.f)).Where(d => d.Length > 0).ToList();
    }

    // ---- a small text format, so the browser can load the model without reflection-based JSON ----

    public string Save()
    {
        var inv = CultureInfo.InvariantCulture;
        var sb = new StringBuilder();
        sb.Append("seq ").AppendLine(SeqWeight.ToString("R", inv));
        for (int i = 0; i <= Parts.Count; i++)
        {
            sb.Append("trans");
            for (int k = 0; k < Parts.Count; k++) sb.Append(' ').Append(Trans[i, k].ToString("0.######", inv));
            sb.AppendLine();
        }
        for (int j = 0; j < Names.Count; j++)
        {
            int K = Parts.Count;
            bool any = false;
            for (int k = 0; k < K; k++) if (Math.Abs(W[j * K + k]) >= 1e-4) any = true;
            if (!any) continue;
            sb.Append(Names[j]);
            for (int k = 0; k < K; k++) sb.Append(' ').Append(W[j * K + k].ToString("0.####", inv));
            sb.AppendLine();
        }
        return sb.ToString();
    }

    public static Model Load(string text)
    {
        var inv = CultureInfo.InvariantCulture;
        var m = new Model();
        var weights = new List<float>();
        int tr = 0;
        foreach (var line in text.Split('\n'))
        {
            if (line.Length == 0) continue;
            var parts = line.TrimEnd('\r').Split(' ');
            if (parts[0] == "seq") { m.SeqWeight = double.Parse(parts[1], inv); continue; }
            if (parts[0] == "trans" && tr <= Parts.Count && parts.Length == Parts.Count + 1)
            {
                for (int k = 0; k < Parts.Count; k++) m.Trans[tr, k] = double.Parse(parts[k + 1], inv);
                tr++;
                continue;
            }
            m.Index[parts[0]] = m.Names.Count;
            m.Names.Add(parts[0]);
            for (int k = 0; k < Parts.Count; k++) weights.Add(float.Parse(parts[k + 1], inv));
        }
        m.W = weights.ToArray();
        return m;
    }

    /// <summary>The trained model that ships inside the library (Resources/model.txt, written by the trainer).</summary>
    public static Model Embedded()
    {
        using var s = typeof(Model).Assembly.GetManifestResourceStream("InterviewCoach.model.txt")
            ?? throw new InvalidOperationException("model.txt is not embedded: run the trainer first");
        using var r = new StreamReader(s);
        return Load(r.ReadToEnd());
    }
}
