import 'dart:math' as math;

import 'catalog.dart';
import 'features.dart';
import 'model.dart';
import 'rank.dart';
import 'trained.dart';

/// One recommended gift, with the reasons the app shows under it.
class Recommendation {
  final Gift gift;
  final double score; // the hybrid logit
  final int match; // 1..99: the score squashed to a percentage (a ranking score, not a promise)
  final List<String> reasons;
  const Recommendation(this.gift, this.score, this.match, this.reasons);
}

/// The recommender the app uses: the learned content-based model plus a little popularity (the hybrid,
/// which scored best on the dev people).
class GiftFinder {
  final GiftModel model;
  final List<double> popularity;
  final double blend;
  GiftFinder(this.model, this.popularity, this.blend);
  factory GiftFinder.trained() =>
      GiftFinder(GiftModel(List<double>.of(trainedWeights)), giftPopularity, popularityBlend);

  double score(Answers a, Gift g) {
    final p = popularity[g.id];
    return model.logit(a, g) + blend * math.log(p / (1 - p));
  }

  List<Recommendation> recommend(Answers a, {int k = 6, List<Gift>? pool}) {
    final top = topK(a, pool ?? catalog, score, k);
    return [
      for (final g in top)
        Recommendation(g, score(a, g), (100 * sigmoid(score(a, g))).round().clamp(1, 99), reasons(a, g))
    ];
  }

  /// Plain-English reasons, from the features that pushed this gift up.
  List<String> reasons(Answers a, Gift g) {
    final out = <String>[];
    final direct = [
      for (final i in a.interests)
        if (g.interests.contains(i)) interestNames[i]
    ];
    if (direct.isNotEmpty) out.add('Loves ${direct.join(' and ').toLowerCase()}');
    // Learned links: an interest they have that the model connects with this gift's interests.
    var bestW = 0.4, link = '';
    for (final i in a.interests) {
      for (final j in g.interests) {
        if (i == j || g.interests.contains(i)) continue;
        final w = model.w[Feats.interest + i * Feats.nI + j];
        if (w > bestW) {
          bestW = w;
          link = '${interestNames[i]} fans often like ${interestNames[j].toLowerCase()} gifts';
        }
      }
    }
    if (link.isNotEmpty) out.add(link);
    if (g.styles.contains(a.style)) out.add('${styleNames[a.style]}, as you asked');
    if (g.vibes.contains(a.vibe)) {
      final v = vibeNames[a.vibe].toLowerCase();
      out.add('Suits ${'aeiou'.contains(v[0]) ? 'an' : 'a'} $v');
    }
    if (overBudget(g.price, a.budget) > 0) {
      out.add('\$${(g.price - budgetMax[a.budget]).round()} over your budget');
    } else if (underBudget(g.price, a.budget) > 0) {
      out.add('Below your budget');
    } else {
      out.add('In your budget');
    }
    if (popularity[g.id] > 0.12) out.add('A gift lots of people love');
    return out;
  }
}
