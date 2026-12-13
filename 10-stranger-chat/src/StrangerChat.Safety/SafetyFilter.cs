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

    public static SafetyFilter Load(string modelPath, float blockThreshold = 0.5f) =>
        new(new MLContext().Model.Load(modelPath, out _), blockThreshold);

    /// <summary>Loads the saved model, or trains and saves one first if there isn't one yet (takes about a minute).</summary>
    public static SafetyFilter LoadOrTrain(string modelPath, string dataPath, Action<string>? log = null, float blockThreshold = 0.5f)
    {
        if (!File.Exists(modelPath))
        {
            log?.Invoke($"No model at {modelPath}: training one from {dataPath} (first run only)...");
            var started = DateTime.UtcNow;
            var (model, schema) = ModelTrainer.Train(MessageData.Load(dataPath));
            ModelTrainer.Save(model, schema, modelPath);
            log?.Invoke($"Model trained in {(DateTime.UtcNow - started).TotalSeconds:F0} s and saved.");
        }
        return Load(modelPath, blockThreshold);
    }

    public SafetyVerdict Check(string text)
    {
        MessagePrediction prediction;
        lock (_gate)
        {
            prediction = _engine.Predict(new MessageInput { Text = text });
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
