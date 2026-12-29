using Microsoft.ML;
using Microsoft.ML.Data;
using Microsoft.ML.Trainers;
using Microsoft.ML.Trainers.FastTree;

namespace FragmentDetective;

public sealed class BlockInput
{
    [VectorType(global::FragmentDetective.Features.Count)]
    public float[] Features { get; set; } = [];
    public string Label { get; set; } = "";
}

public sealed class BlockOutput
{
    [ColumnName("PredictedLabel")]
    public string PredictedLabel { get; set; } = "";
    public float[] Score { get; set; } = [];
}

/// <summary>One candidate model: an ML.NET multiclass trainer and its settings.</summary>
public sealed record ModelSettings(string Name, string Kind, double L2 = 0, int Trees = 0, int Leaves = 0, int MinLeaf = 0);

public sealed record Guess(string Type, float Confidence, (string Type, float P)[] Top);

/// <summary>The learned block classifier (ML.NET), with its class names and a thread-safe predict.</summary>
public sealed class Detector
{
    public const int Seed = 7;

    public static readonly ModelSettings[] Candidates =
    [
        new("Maximum entropy (SDCA), L2 1e-4", "sdca", L2: 1e-4),
        new("Maximum entropy (SDCA), L2 1e-2", "sdca", L2: 1e-2),
        new("Boosted trees (FastTree, one-vs-all), 100 trees x 20 leaves", "fasttree", Trees: 100, Leaves: 20, MinLeaf: 10),
        new("Boosted trees (FastTree, one-vs-all), 200 trees x 31 leaves", "fasttree", Trees: 200, Leaves: 31, MinLeaf: 5),
    ];

    readonly MLContext _ml;
    readonly ITransformer _model;
    readonly DataViewSchema _inputSchema;
    readonly PredictionEngine<BlockInput, BlockOutput> _engine;
    readonly object _lock = new();
    public string[] Classes { get; }

    Detector(MLContext ml, ITransformer model, DataViewSchema inputSchema)
    {
        _ml = ml;
        _model = model;
        _inputSchema = inputSchema;
        _engine = ml.Model.CreatePredictionEngine<BlockInput, BlockOutput>(model, inputSchema);
        Classes = ClassNames(ml, model, inputSchema);
    }

    static string[] ClassNames(MLContext ml, ITransformer model, DataViewSchema inputSchema)
    {
        var empty = ml.Data.LoadFromEnumerable(new[] { new BlockInput { Features = new float[Features.Count], Label = "txt" } });
        var schema = model.GetOutputSchema(empty.Schema);
        VBuffer<ReadOnlyMemory<char>> names = default;
        var score = schema["Score"];
        if (score.HasSlotNames()) score.GetSlotNames(ref names);
        else schema["Label"].GetKeyValues(ref names);
        return names.DenseValues().Select(x => x.ToString()).ToArray();
    }

    static IDataView ToView(MLContext ml, IEnumerable<(string Type, byte[] Bytes)> rows) =>
        ml.Data.LoadFromEnumerable(rows.Select(r => new BlockInput { Features = Features.Compute(r.Bytes), Label = r.Type }).ToList());

    public static Detector Train(IEnumerable<(string Type, byte[] Bytes)> rows, ModelSettings s)
    {
        var ml = new MLContext(seed: Seed);
        var data = ToView(ml, rows);
        var prefix = ml.Transforms.Conversion.MapValueToKey("Label").Append(ml.Transforms.NormalizeMinMax("Features"));
        IEstimator<ITransformer> pipeline;
        if (s.Kind == "sdca")
        {
            var trainer = ml.MulticlassClassification.Trainers.SdcaMaximumEntropy(new SdcaMaximumEntropyMulticlassTrainer.Options
            {
                L2Regularization = (float)s.L2, NumberOfThreads = 1, MaximumNumberOfIterations = 100,
            });
            pipeline = prefix.Append(trainer).Append(ml.Transforms.Conversion.MapKeyToValue("PredictedLabel"));
        }
        else
        {
            var binary = ml.BinaryClassification.Trainers.FastTree(new FastTreeBinaryTrainer.Options
            {
                NumberOfTrees = s.Trees, NumberOfLeaves = s.Leaves, MinimumExampleCountPerLeaf = s.MinLeaf, LearningRate = 0.1,
                NumberOfThreads = 1,
            });
            pipeline = prefix.Append(ml.MulticlassClassification.Trainers.OneVersusAll(binary))
                .Append(ml.Transforms.Conversion.MapKeyToValue("PredictedLabel"));
        }
        var model = pipeline.Fit(data);
        return new Detector(ml, model, data.Schema);
    }

    /// <summary>The same model as JSON for the browser (see ModelExport).</summary>
    public void ExportJson(string path) => ModelExport.ToJson(_model, Classes, path);

    public void Save(string path)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        _ml.Model.Save(_model, _inputSchema, path);
    }

    public static Detector Load(string path)
    {
        var ml = new MLContext(seed: Seed);
        var model = ml.Model.Load(path, out var schema);
        return new Detector(ml, model, schema);
    }

    /// <summary>Probabilities for every class, scaled to add up to 1.</summary>
    public Guess Predict(ReadOnlySpan<byte> block)
    {
        var input = new BlockInput { Features = Features.Compute(block) };
        BlockOutput o;
        lock (_lock) o = _engine.Predict(input);
        return ToGuess(o.Score);
    }

    Guess ToGuess(float[] score)
    {
        double total = 0;
        foreach (var v in score) total += Math.Max(0, v);
        var probs = Classes.Select((c, i) => (Type: c, P: total > 0 ? (float)(Math.Max(0, score[i]) / total) : 1f / Classes.Length))
            .OrderByDescending(x => x.P).ThenBy(x => x.Type, StringComparer.Ordinal).ToArray();
        return new Guess(probs[0].Type, probs[0].P, probs.Take(3).ToArray());
    }

    /// <summary>Predicts many blocks at once (much faster than one by one).</summary>
    public List<Guess> PredictMany(IReadOnlyList<byte[]> blocks)
    {
        var view = ToView(_ml, blocks.Select(b => ("txt", b)));
        var scored = _model.Transform(view);
        return _ml.Data.CreateEnumerable<BlockOutput>(scored, reuseRowObject: false).Select(o => ToGuess(o.Score)).ToList();
    }
}
