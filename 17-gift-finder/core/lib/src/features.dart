import 'dart:math' as math;

import 'catalog.dart';

/// What the model sees for one (answers, gift) pair: sparse features made by crossing each answer
/// with the matching tags of the gift. The model learns one weight per feature.
///
/// Blocks (offset, size):
///   interest asked x gift interest     15 x 15
///   who x who the gift suits            6 x 6,  plus "gift doesn't suit them"
///   style asked x gift style            5 x 5
///   vibe x gift vibe                    5 x 5
///   budget x gift price band            4 x 4,  plus how far over / under the budget
///   gift on its own                    styles 5, vibes 5, number of interests 4, bias 1
class Feats {
  static const nI = 15, nW = 6, nS = 5, nV = 5, nB = 4;
  static const interest = 0;
  static const who = interest + nI * nI; // 225
  static const notSuit = who + nW * nW; // 261
  static const style = notSuit + 1; // 262
  static const vibe = style + nS * nS; // 287
  static const budget = vibe + nV * nV; // 312
  static const over = budget + nB * nB; // 328
  static const under = over + 1; // 329
  static const giftStyle = under + 1; // 330
  static const giftVibe = giftStyle + nS; // 335
  static const giftNInt = giftVibe + nV; // 340
  static const bias = giftNInt + 4; // 344
  static const size = bias + 1; // 345

  /// Which block a feature belongs to, for explanations and the "what the model learned" view.
  static String block(int f) {
    if (f < who) return 'interests';
    if (f <= notSuit) return 'who';
    if (f < vibe) return 'style';
    if (f < budget) return 'vibe';
    if (f < giftStyle) return 'budget';
    return 'gift';
  }
}

class SparseVec {
  final List<int> idx;
  final List<double> val;
  SparseVec(this.idx, this.val);
}

/// How far above the budget the price is, as a fraction of the budget's top (0 when within budget).
double overBudget(double price, int b) => math.max(0.0, price / budgetMax[b] - 1.0);

/// How far below the budget's lower end the price is (0 when within budget; always 0 for "under \$25").
double underBudget(double price, int b) => b == 0 ? 0.0 : math.max(0.0, 1.0 - price / budgetMin[b]);

SparseVec features(Answers a, Gift g) {
  final idx = <int>[], val = <double>[];
  void add(int i, double v) {
    idx.add(i);
    val.add(v);
  }

  if (g.interests.isNotEmpty) {
    final w = 1 / math.sqrt(g.interests.length);
    for (final ia in a.interests) {
      for (final ig in g.interests) {
        add(Feats.interest + ia * Feats.nI + ig, w);
      }
    }
  }
  for (final wg in g.who) {
    add(Feats.who + a.who * Feats.nW + wg, 1);
  }
  if (!g.suits(a.who)) add(Feats.notSuit, 1);
  for (final s in g.styles) {
    add(Feats.style + a.style * Feats.nS + s, 1);
  }
  for (final v in g.vibes) {
    add(Feats.vibe + a.vibe * Feats.nV + v, 1);
  }
  add(Feats.budget + a.budget * Feats.nB + g.bucket, 1);
  final o = overBudget(g.price, a.budget), u = underBudget(g.price, a.budget);
  if (o > 0) add(Feats.over, o);
  if (u > 0) add(Feats.under, u);
  for (final s in g.styles) {
    add(Feats.giftStyle + s, 1);
  }
  for (final v in g.vibes) {
    add(Feats.giftVibe + v, 1);
  }
  add(Feats.giftNInt + math.min(g.interests.length, 3), 1);
  add(Feats.bias, 1);
  return SparseVec(idx, val);
}
