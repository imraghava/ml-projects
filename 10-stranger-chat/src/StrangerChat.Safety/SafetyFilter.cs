using Microsoft.ML;
using Microsoft.ML.Data;

namespace StrangerChat.Safety;

/// <summary>The model's decision about one message.</summary>
/// <param name="Allowed">True when the message can be delivered.</param>
/// <param name="Label">The most likely label: Safe, Abusive or Spam.</param>
/// <param name="Risk">Probability that the message is not Safe (0 to 1).</param>
/// <param name="Scores">Probability of each label.</param>
/// <param name="Reason">A friendly explanation for the sender when the message is blocked.</param>
public sealed record SafetyVerdict(bool Allowed, string Label, float Risk, IReadOnlyDictionary<string, float> Scores, string? Reason);

/// <summary>
/// Checks every chat message with the trained ML.NET model before it reaches the other person.
/// A message is blocked when the model is at least <see cref="BlockThreshold"/> sure it is not Safe.
/// The threshold is measured when the model is trained (see <see cref="ModelTrainer.ChooseThreshold"/>).
/// </summary>
public sealed class SafetyFilter
{
    private readonly PredictionEngine<MessageInput, MessagePrediction> _engine;
    private readonly string[] _labels;
    private readonly Lock _gate = new();   // a PredictionEngine is not thread-safe

    public float BlockThreshold { get; }

    public SafetyFilter(ITransformer model, float blockThreshold = 0.5f)
    {
        _engine = new MLContext().Model.CreatePredictionEngine<MessageInput, MessagePrediction>(model);
        _labels = ScoreLabels(_engine.OutputSchema);
        BlockThreshold = blockThreshold;
    }

    /// <summary>Loads a saved model with the threshold saved next to it (or <paramref name="thresholdOverride"/>).</summary>
    public static SafetyFilter Load(string modelPath, float? thresholdOverride = null) =>
        new(new MLContext().Model.Load(modelPath, out _), thresholdOverride ?? ModelTrainer.LoadThreshold(modelPath) ?? 0.5f);

    /// <summary>Loads the saved model, or trains and saves one first if there isn't one yet (a minute or two).</summary>
    public static SafetyFilter LoadOrTrain(string modelPath, string dataPath, Action<string>? log = null, float? thresholdOverride = null)
    {
        if (!File.Exists(modelPath))
        {
            log?.Invoke($"No model at {modelPath}: training one from {dataPath} (first run only)...");
            var started = DateTime.UtcNow;
            var (model, schema, threshold) = ModelTrainer.TrainForApp(MessageData.Load(dataPath));
            ModelTrainer.Save(model, schema, modelPath);
            ModelTrainer.SaveThreshold(modelPath, threshold);
            log?.Invoke($"Model trained in {(DateTime.UtcNow - started).TotalSeconds:F0} s and saved (block threshold {threshold:F2}).");
        }
        return Load(modelPath, thresholdOverride);
    }

    public SafetyVerdict Check(string text)
    {
        var clean = TextCleaner.ForModel(text);
        if (clean.Length == 0)   // only emoji, a link or contact details: nothing for the model to judge
        {
            var none = Labels.All.ToDictionary(l => l, l => l == Labels.Safe ? 1f : 0f);
            return new SafetyVerdict(true, Labels.Safe, 0f, none, null);
        }

        MessagePrediction prediction;
        lock (_gate)
        {
            prediction = _engine.Predict(new MessageInput { Text = clean });
        }
        var scores = new Dictionary<string, float>();
        for (var i = 0; i < _labels.Length && i < prediction.Score.Length; i++) scores[_labels[i]] = prediction.Score[i];

        var risk = 1f - scores.GetValueOrDefault(Labels.Safe);
        var worst = scores.GetValueOrDefault(Labels.Spam) > scores.GetValueOrDefault(Labels.Abusive) ? Labels.Spam : Labels.Abusive;
        var allowed = risk < BlockThreshold;
        var reason = allowed ? null : worst == Labels.Spam
            ? "This looks like spam or a scam, so it wasn't sent."
            : "This looks hurtful or abusive, so it wasn't sent. Keep it friendly.";
        return new SafetyVerdict(allowed, allowed ? Labels.Safe : worst, risk, scores, reason);
    }

    /// <summary>The label for each position of the Score array, read from the model itself.</summary>
    private static string[] ScoreLabels(DataViewSchema schema)
    {
        VBuffer<ReadOnlyMemory<char>> names = default;
        var score = schema["Score"];
        if (score.Annotations.Schema.GetColumnOrNull("SlotNames") is not null)
        {
            score.Annotations.GetValue("SlotNames", ref names);
        }
        else
        {
            schema["Label"].Annotations.GetValue("KeyValues", ref names);
        }
        return names.DenseValues().Select(n => n.ToString()).ToArray();
    }
}
