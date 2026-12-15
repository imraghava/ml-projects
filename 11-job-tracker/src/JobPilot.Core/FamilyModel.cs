using Microsoft.ML;
using Microsoft.ML.Data;
using Microsoft.ML.Trainers;
using Microsoft.ML.Transforms.Text;

namespace JobPilot.Core;

public sealed class FamilyInput
{
    public string Text { get; set; } = "";
    public string Label { get; set; } = "";
    public float Weight { get; set; } = 1f;
}

public sealed class FamilyOutput
{
    public string PredictedLabel { get; set; } = "";
    public float[] Score { get; set; } = [];
}

/// <summary>
/// The ML.NET model: reads a job title or posting and predicts which of the 22 occupation
/// families it belongs to (Healthcare Support, Construction and Extraction, ...).
/// </summary>
public sealed class FamilyModel
{
    private readonly PredictionEngine<FamilyInput, FamilyOutput> _engine;
    private readonly Lock _gate = new();   // a PredictionEngine is not thread-safe

    /// <summary>The family code for each position of the probability array.</summary>
    public IReadOnlyList<string> Families { get; }

    public FamilyModel(ITransformer model)
    {
        _engine = new MLContext().Model.CreatePredictionEngine<FamilyInput, FamilyOutput>(model);
        VBuffer<ReadOnlyMemory<char>> names = default;
        var score = _engine.OutputSchema["Score"];
        if (score.Annotations.Schema.GetColumnOrNull("SlotNames") is not null) score.Annotations.GetValue("SlotNames", ref names);
        else _engine.OutputSchema["Label"].Annotations.GetValue("KeyValues", ref names);
        Families = names.DenseValues().Select(n => n.ToString()).ToArray();
    }

    /// <summary>
    /// 1. FeaturizeText: words, word pairs ("registered nurse") and 4-letter pieces ("nurs"), which
    ///    also match variants such as "nursing" or "nurses".
    /// 2. LbfgsMaximumEntropy: multiclass logistic regression, one weight per feature per family.
    ///    One thread, so the same data always gives exactly the same model.
    /// </summary>
    public static IEstimator<ITransformer> Pipeline(MLContext ml) =>
        ml.Transforms.Conversion.MapValueToKey("Label")
            .Append(ml.Transforms.Text.FeaturizeText("Features", new TextFeaturizingEstimator.Options
            {
                KeepPunctuations = false,
                KeepNumbers = true,
                WordFeatureExtractor = new WordBagEstimator.Options { NgramLength = 2, UseAllLengths = true },
                CharFeatureExtractor = new WordBagEstimator.Options { NgramLength = 4, UseAllLengths = false },
            }, "Text"))
            .Append(ml.MulticlassClassification.Trainers.LbfgsMaximumEntropy(new LbfgsMaximumEntropyMulticlassTrainer.Options
            {
                LabelColumnName = "Label",
                FeatureColumnName = "Features",
                ExampleWeightColumnName = "Weight",
                L2Regularization = 0.25f,
                L1Regularization = 0f,
                NumberOfThreads = 1,
            }))
            .Append(ml.Transforms.Conversion.MapKeyToValue("PredictedLabel"));

    /// <summary>Rows used for training: everything except texts O*NET lists under two different families.</summary>
    public static List<TrainingRow> Usable(IEnumerable<TrainingRow> rows) => rows.Where(r => !r.Ambiguous).ToList();

    /// <summary>Trains on <paramref name="rows"/>, weighting families equally so small ones still count.</summary>
    public static (ITransformer Model, DataViewSchema Schema) Train(IReadOnlyList<TrainingRow> rows, int seed = 42)
    {
        var ml = new MLContext(seed);
        var counts = rows.GroupBy(r => r.Family).ToDictionary(g => g.Key, g => g.Count());
        var data = ml.Data.LoadFromEnumerable(rows.Select(r => new FamilyInput
        {
            Text = r.Text,
            Label = r.Family,
            Weight = (float)rows.Count / (counts.Count * counts[r.Family]),
        }));
        return (Pipeline(ml).Fit(data), data.Schema);
    }

    public static void Save(ITransformer model, DataViewSchema schema, string path)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        var tmp = $"{path}.{Guid.NewGuid():N}.tmp";
        new MLContext().Model.Save(model, schema, tmp);
        File.Move(tmp, path, overwrite: true);
    }

    public static FamilyModel Load(string path) => new(new MLContext().Model.Load(path, out _));

    /// <summary>Loads the saved model, or trains and saves it first (a few minutes, first run only).</summary>
    public static FamilyModel LoadOrTrain(ProjectPaths paths, Action<string>? log = null)
    {
        if (!File.Exists(paths.Model))
        {
            log?.Invoke($"No model at {paths.Model}: training it from data/training.csv (first run only, a few minutes)...");
            var started = DateTime.UtcNow;
            var (model, schema) = Train(Usable(paths.LoadTraining()));
            Save(model, schema, paths.Model);
            log?.Invoke($"Model trained in {(DateTime.UtcNow - started).TotalSeconds:F0} s and saved.");
        }
        return Load(paths.Model);
    }

    /// <summary>Probability of each family for <paramref name="text"/>.</summary>
    public Dictionary<string, float> Predict(string text)
    {
        FamilyOutput output;
        lock (_gate)
        {
            output = _engine.Predict(new FamilyInput { Text = text });
        }
        var result = new Dictionary<string, float>(Families.Count);
        for (var i = 0; i < Families.Count && i < output.Score.Length; i++) result[Families[i]] = output.Score[i];
        return result;
    }

    /// <summary>The title says the most about a job, so it counts 70%; the posting text 30%.</summary>
    public const float TitleWeight = 0.7f;

    public Dictionary<string, float> Predict(string title, string posting)
    {
        title = title.Trim();
        posting = posting.Trim();
        if (posting.Length == 0) return Predict(title);
        if (title.Length == 0) return Predict(posting);
        var t = Predict(title);
        var p = Predict(posting);
        return t.Keys.ToDictionary(k => k, k => TitleWeight * t[k] + (1 - TitleWeight) * p.GetValueOrDefault(k));
    }
}
