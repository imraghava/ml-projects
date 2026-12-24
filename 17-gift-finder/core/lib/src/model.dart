import 'dart:math' as math;

import 'catalog.dart';
import 'features.dart';
import 'rng.dart';

/// One training example: the answers someone gave, a gift, and whether the person loved it.
class Example {
  final Answers answers;
  final Gift gift;
  final bool liked;
  const Example(this.answers, this.gift, this.liked);
}

double sigmoid(double z) => z >= 0 ? 1 / (1 + math.exp(-z)) : math.exp(z) / (1 + math.exp(z));

/// Logistic regression on the crossed features: P(loved | answers, gift) = sigmoid(w · features).
/// Written from scratch: AdaGrad stochastic gradient descent with an L2 penalty.
class GiftModel {
  final List<double> w;
  GiftModel(this.w) {
    if (w.length != Feats.size) throw ArgumentError('expected ${Feats.size} weights, got ${w.length}');
  }
  GiftModel.zeros() : w = List<double>.filled(Feats.size, 0.0);

  double logit(Answers a, Gift g) {
    final f = features(a, g);
    var z = 0.0;
    for (var k = 0; k < f.idx.length; k++) {
      z += w[f.idx[k]] * f.val[k];
    }
    return z;
  }

  double prob(Answers a, Gift g) => sigmoid(logit(a, g));

  /// How much each block of features adds to this gift's score (used to explain a recommendation).
  Map<String, double> contributions(Answers a, Gift g) {
    final f = features(a, g);
    final out = <String, double>{};
    for (var k = 0; k < f.idx.length; k++) {
      final b = Feats.block(f.idx[k]);
      out[b] = (out[b] ?? 0) + w[f.idx[k]] * f.val[k];
    }
    return out;
  }

  /// Mean log-loss on a set of examples.
  double logLoss(List<Example> xs) {
    var s = 0.0;
    for (final e in xs) {
      final p = prob(e.answers, e.gift).clamp(1e-12, 1 - 1e-12);
      s -= e.liked ? math.log(p) : math.log(1 - p);
    }
    return s / xs.length;
  }

  static GiftModel train(List<Example> data, {double l2 = 1e-4, int epochs = 8, double lr = 0.2, int seed = 7}) {
    final m = GiftModel.zeros();
    final g2 = List<double>.filled(Feats.size, 1e-8);
    final order = List<int>.generate(data.length, (i) => i);
    final rng = Rng(seed);
    final feats = [for (final e in data) features(e.answers, e.gift)];
    for (var ep = 0; ep < epochs; ep++) {
      rng.shuffle(order);
      for (final i in order) {
        final f = feats[i];
        var z = 0.0;
        for (var k = 0; k < f.idx.length; k++) {
          z += m.w[f.idx[k]] * f.val[k];
        }
        final err = sigmoid(z) - (data[i].liked ? 1.0 : 0.0);
        for (var k = 0; k < f.idx.length; k++) {
          final j = f.idx[k];
          final grad = err * f.val[k] + l2 * m.w[j];
          g2[j] += grad * grad;
          m.w[j] -= lr * grad / math.sqrt(g2[j]);
        }
      }
    }
    return m;
  }
}
