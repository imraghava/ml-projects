using System.Collections;
using System.Collections.Immutable;
using System.Reflection;
using System.Text.Json;
using Microsoft.ML;
using Microsoft.ML.Calibrators;
using Microsoft.ML.Data;
using Microsoft.ML.Trainers;
using Microsoft.ML.Trainers.FastTree;
using Microsoft.ML.Transforms;

namespace FragmentDetective;

/// <summary>
/// Writes the trained ML.NET pipeline (min-max scaling, then one boosted-tree ensemble per file type with Platt
/// calibration) as plain JSON, so the static web page can run exactly the same model in the browser.
/// </summary>
public static class ModelExport
{
    public static void ToJson(ITransformer model, string[] classes, string path)
    {
        float[]? scale = null, offset = null;
        object? ova = null;
        foreach (var t in Flatten(model))
        {
            if (t is NormalizingTransformer n)
            {
                var p = n.GetNormalizerModelParameters(0) as NormalizingTransformer.AffineNormalizerModelParameters<ImmutableArray<float>>
                        ?? throw new InvalidOperationException("expected an affine (min-max) normalizer");
                scale = p.Scale.ToArray();
                offset = p.Offset.IsDefaultOrEmpty ? new float[scale.Length] : p.Offset.ToArray();
            }
            else if (t is MulticlassPredictionTransformer<OneVersusAllModelParameters> m) ova = m.Model;
        }
        if (scale is null || ova is null) throw new InvalidOperationException("export supports the min-max + FastTree one-vs-all model only");

        var subs = SubModels(ova);
        var models = new List<object>();
        foreach (var sub in subs)
        {
            var calibrated = (CalibratedModelParametersBase<FastTreeBinaryModelParameters, PlattCalibrator>)sub;
            var ens = calibrated.SubModel.TrainedTreeEnsemble;
            var trees = ens.Trees.Select((tr, i) => new
            {
                weight = ens.TreeWeights[i],
                left = tr.LeftChild.ToArray(), right = tr.RightChild.ToArray(),
                feature = tr.NumericalSplitFeatureIndexes.ToArray(), threshold = tr.NumericalSplitThresholds.ToArray(),
                leaf = tr.LeafValues.ToArray(),
            }).ToList();
            models.Add(new { bias = ens.Bias, platt_slope = calibrated.Calibrator.Slope, platt_offset = calibrated.Calibrator.Offset, trees });
        }
        var json = new { kind = "minmax+fasttree-ova", features = Features.Count, block_size = Features.BlockSize, classes, scale, offset, models };
        File.WriteAllText(path, JsonSerializer.Serialize(json));
    }

    static IEnumerable<ITransformer> Flatten(ITransformer t)
    {
        if (t is IEnumerable<ITransformer> chain)
        {
            foreach (var c in chain)
                foreach (var x in Flatten(c)) yield return x;
        }
        else yield return t;
    }

    static List<object> SubModels(object ova)
    {
        var prop = ova.GetType().GetProperty("SubModelParameters", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)
                   ?? throw new InvalidOperationException("OneVersusAllModelParameters.SubModelParameters not found");
        var value = prop.GetValue(ova)!;
        return ((IEnumerable)value).Cast<object>().ToList();
    }
}
