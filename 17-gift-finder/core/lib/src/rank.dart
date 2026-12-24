import 'dart:math' as math;

import 'catalog.dart';
import 'features.dart';

/// Scores a gift for some answers; higher is better.
typedef Scorer = double Function(Answers a, Gift g);

/// The gifts with the highest scores, best first (ties go to the lower id, so it's deterministic).
List<Gift> topK(Answers a, List<Gift> pool, Scorer score, int k) {
  final scored = [for (final g in pool) MapEntry(g, score(a, g))];
  scored.sort((x, y) {
    final c = y.value.compareTo(x.value);
    return c != 0 ? c : x.key.id.compareTo(y.key.id);
  });
  return [for (final e in scored.take(k)) e.key];
}

/// The hand-written baseline: count matching tags, skip gifts that don't suit the person, punish going over
/// budget. This is the "obvious" content-based recommender with weights I picked by hand.
double tagRules(Answers a, Gift g) {
  var s = 0.0;
  for (final i in a.interests) {
    if (g.interests.contains(i)) s += 2;
  }
  if (g.styles.contains(a.style)) s += 1;
  if (g.vibes.contains(a.vibe)) s += 0.5;
  if (!g.suits(a.who)) s -= 10;
  if (overBudget(g.price, a.budget) > 0) s -= 3;
  return s;
}

// ---- ranking metrics ----

/// 1 if at least one of the top k is relevant.
double hitAtK(List<Gift> ranked, Set<int> relevant, int k) =>
    ranked.take(k).any((g) => relevant.contains(g.id)) ? 1 : 0;

/// Share of the top k that are relevant.
double precisionAtK(List<Gift> ranked, Set<int> relevant, int k) =>
    ranked.take(k).where((g) => relevant.contains(g.id)).length / k;

/// Normalised discounted cumulative gain with graded relevance (the gift's true rank among the relevant).
double ndcgAtK(List<Gift> ranked, Map<int, double> gain, int k) {
  var dcg = 0.0;
  for (var i = 0; i < math.min(k, ranked.length); i++) {
    dcg += (gain[ranked[i].id] ?? 0) / (math.log(i + 2) / math.ln2);
  }
  final ideal = gain.values.toList()..sort((a, b) => b.compareTo(a));
  var idcg = 0.0;
  for (var i = 0; i < math.min(k, ideal.length); i++) {
    idcg += ideal[i] / (math.log(i + 2) / math.ln2);
  }
  return idcg == 0 ? 0 : dcg / idcg;
}
