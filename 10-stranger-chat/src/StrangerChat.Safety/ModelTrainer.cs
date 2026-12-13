using Microsoft.ML;
using Microsoft.ML.Trainers;
using Microsoft.ML.Transforms.Text;

namespace StrangerChat.Safety;

public enum Algorithm { Sdca, Lbfgs }

/// <summary>One way to train the model, compared against the others on a validation set.</summary>
public sealed record ModelSettings(string Name, Algorithm Algorithm, bool BalanceLabels, float? L2 = null);

/// <summary>Trains the ML.NET model that decides whether a message is Safe, Abusive or Spam.</summary>
public static class ModelTrainer
{
    /// <summary>The settings compared by the trainer. <see cref="Default"/> is the one that won.</summary>
    public static readonly ModelSettings[] Candidates =
    [
        new("SDCA, labels balanced", Algorithm.Sdca, BalanceLabels: true),
        new("SDCA, natural label mix", Algorithm.Sdca, BalanceLabels: false),
        new("L-BFGS, labels balanced, light regularisation", Algorithm.Lbfgs, BalanceLabels: true, L2: 0.25f),
        new("L-BFGS, labels balanced, stronger regularisation", Algorithm.Lbfgs, BalanceLabels: true, L2: 2f),
    ];

    public static ModelSettings Default => Candidates[2];

    /// <summary>
    /// The whole model in four steps:
    /// 1. turn the label text into a number,
    /// 2. turn the message into features: words, word pairs ("shut up") and 4-letter pieces ("idio"),
    ///    which still match misspellings like "id1ot" or "loooser",
    /// 3. learn one weight per feature with multiclass logistic regression,
    /// 4. turn the predicted number back into the label text.
    /// </summary>
    public static IEstimator<ITransformer> BuildPipeline(MLContext ml, ModelSettings settings)
    {
        var features = ml.Transforms.Conversion.MapValueToKey("Label")
            .Append(ml.Transforms.Text.FeaturizeText("Features", new TextFeaturizingEstimator.Options
            {
                KeepPunctuations = false,
                KeepNumbers = true,
                WordFeatureExtractor = new WordBagEstimator.Options { NgramLength = 2, UseAllLengths = true },
                CharFeatureExtractor = new WordBagEstimator.Options { NgramLength = 4, UseAllLengths = false },
            }, "Text"));

        IEstimator<ITransformer> trainer = settings.Algorithm == Algorithm.Lbfgs
            ? ml.MulticlassClassification.Trainers.LbfgsMaximumEntropy(new LbfgsMaximumEntropyMulticlassTrainer.Options
            {
                LabelColumnName = "Label",
                FeatureColumnName = "Features",
                ExampleWeightColumnName = "Weight",
                L2Regularization = settings.L2 ?? 1f,
                L1Regularization = 0f,
            })
            : ml.MulticlassClassification.Trainers.SdcaMaximumEntropy(new SdcaMaximumEntropyMulticlassTrainer.Options
            {
                LabelColumnName = "Label",
                FeatureColumnName = "Features",
                ExampleWeightColumnName = "Weight",
                MaximumNumberOfIterations = 30,
            });

        return features.Append(trainer).Append(ml.Transforms.Conversion.MapKeyToValue("PredictedLabel"));
    }

    /// <summary>
    /// Trains on <paramref name="rows"/>. With BalanceLabels, rare labels get a bigger weight
    /// (spam is only a few percent of the data), so the model can't score well by ignoring them.
    /// </summary>
    public static (ITransformer Model, DataViewSchema Schema) Train(IReadOnlyList<MessageRow> rows, ModelSettings? settings = null, int seed = 42)
    {
        settings ??= Default;
        var ml = new MLContext(seed);
        var counts = rows.GroupBy(r => r.Label).ToDictionary(g => g.Key, g => g.Count());
        var inputs = rows.Select(r => new MessageInput
        {
            Text = r.Text,
            Label = r.Label,
            Weight = settings.BalanceLabels ? (float)rows.Count / (counts.Count * counts[r.Label]) : 1f,
        }).ToList();
        var data = ml.Data.LoadFromEnumerable(inputs);
        return (BuildPipeline(ml, settings).Fit(data), data.Schema);
    }

    public static void Save(ITransformer model, DataViewSchema schema, string path)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(path))!);
        var tmp = $"{path}.{Guid.NewGuid():N}.tmp";   // unique, so two trainers never collide
        new MLContext().Model.Save(model, schema, tmp);
        File.Move(tmp, path, overwrite: true);
    }

    /// <summary>Shuffles with a fixed seed and splits each label 80/20, so both parts keep the same mix.</summary>
    public static (List<MessageRow> Train, List<MessageRow> Test) Split(IReadOnlyList<MessageRow> rows, double testFraction = 0.2, int seed = 42)
    {
        var rng = new Random(seed);
        var train = new List<MessageRow>();
        var test = new List<MessageRow>();
        foreach (var group in rows.GroupBy(r => r.Label))
        {
            var shuffled = group.OrderBy(_ => rng.Next()).ToList();
            var nTest = (int)Math.Round(shuffled.Count * testFraction);
            test.AddRange(shuffled.Take(nTest));
            train.AddRange(shuffled.Skip(nTest));
        }
        return (train, test);
    }
}
