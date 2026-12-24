// Trains the gift model and measures it honestly. Writes reports/results.json, reports/RESULTS.md and
// lib/src/trained.dart (the weights that ship in the app).
//
//   cd core && dart run bin/train.dart                     (writes ../reports and lib/src/trained.dart)
//   dart run bin/train.dart /tmp/rt/reports /tmp/rt/lib    (somewhere else, to check the committed files)
//
// Split: 120 gifts for training, 30 gifts held out completely (never shown in training), and three
// separate groups of simulated people: 4,000 to train, 600 to choose settings (dev), 2,000 to test once.
import 'dart:convert';
import 'dart:io';
import 'dart:math' as math;

import '../lib/src/catalog.dart';
import '../lib/src/features.dart';
import '../lib/src/model.dart';
import '../lib/src/rank.dart';
import '../lib/src/rng.dart';
import '../lib/src/simulator.dart';

const nTrain = 4000, nDev = 600, nTest = 2000, shownPerPerson = 30, likedPerPerson = 8, nNewGifts = 30;
const relAll = 10, relNew = 5, k = 5, kN = 10;

double r4(double x) => (x * 10000).round() / 10000;

List<Gift> byUtility(Person p, List<Gift> pool) {
  final xs = List<Gift>.of(pool);
  final u = {for (final g in pool) g.id: p.utility(g)};
  xs.sort((a, b) {
    final c = u[b.id]!.compareTo(u[a.id]!);
    return c != 0 ? c : a.id.compareTo(b.id);
  });
  return xs;
}

Map<String, double> evaluate(List<Person> people, List<Gift> pool, int nRel, Scorer Function(int person) scorerFor) {
  var top1 = 0.0, hit = 0.0, prec = 0.0, ndcg = 0.0, over = 0.0, unsuited = 0.0;
  for (var i = 0; i < people.length; i++) {
    final p = people[i];
    final truth = byUtility(p, pool).take(nRel).toList();
    final rel = {for (final g in truth) g.id};
    final gain = {for (var r = 0; r < truth.length; r++) truth[r].id: (nRel - r) / nRel};
    final ranked = topK(p.answers, pool, scorerFor(i), kN);
    top1 += precisionAtK(ranked, rel, 1);
    hit += hitAtK(ranked, rel, k);
    prec += precisionAtK(ranked, rel, k);
    ndcg += ndcgAtK(ranked, gain, kN);
    for (final g in ranked.take(k)) {
      if (overBudget(g.price, p.budget) > 0) over += 1 / k;
      if (!g.suits(p.who)) unsuited += 1 / k;
    }
  }
  final n = people.length;
  return {
    'top_pick_is_favourite': r4(top1 / n),
    'hit_at_5': r4(hit / n),
    'precision_at_5': r4(prec / n),
    'ndcg_at_10': r4(ndcg / n),
    'over_budget_in_top5': r4(over / n),
    'unsuitable_in_top5': r4(unsuited / n),
  };
}

void main(List<String> args) {
  final reportsDir = args.isNotEmpty ? args[0] : '../reports';
  final libDir = args.length > 1 ? args[1] : 'lib/src';
  final sw = Stopwatch()..start();

  // ---- split the gifts ----
  final ids = List<int>.generate(catalog.length, (i) => i);
  Rng(17).shuffle(ids);
  final newIds = ids.take(nNewGifts).toSet();
  final trainGifts = catalog.where((g) => !newIds.contains(g.id)).toList();
  final newGifts = catalog.where((g) => newIds.contains(g.id)).toList();

  // ---- simulated people and training examples ----
  final train = simulatePeople(nTrain, 1), dev = simulatePeople(nDev, 2), test = simulatePeople(nTest, 3);
  final data = <Example>[];
  final shown = List<int>.filled(catalog.length, 0), liked = List<int>.filled(catalog.length, 0);
  final pick = Rng(99);
  for (final p in train) {
    final top = byUtility(p, trainGifts).take(likedPerPerson).map((g) => g.id).toSet();
    final pool = List<Gift>.of(trainGifts);
    pick.shuffle(pool);
    for (final g in pool.take(shownPerPerson)) {
      final y = top.contains(g.id);
      data.add(Example(p.answers, g, y));
      shown[g.id]++;
      if (y) liked[g.id]++;
    }
  }
  final positives = data.where((e) => e.liked).length;
  final base = positives / data.length;
  // Popularity: how often each training gift was loved when shown (smoothed towards the average).
  final pop = [
    for (var i = 0; i < catalog.length; i++) (liked[i] + 10 * base) / (shown[i] + 10),
  ];
  double logitOf(double p) => math.log(p / (1 - p));

  Scorer randomScorer(int person) {
    final r = Rng(5000 + person);
    final s = [for (var i = 0; i < catalog.length; i++) r.nextDouble()];
    return (a, g) => s[g.id];
  }

  // ---- choose the L2 penalty on the dev people ----
  final grid = <Map<String, dynamic>>[];
  GiftModel? best;
  var bestL2 = 0.0, bestScore = -1.0;
  for (final l2 in [1e-5, 1e-4, 1e-3, 3e-3]) {
    final m = GiftModel.train(data, l2: l2);
    final d = evaluate(dev, catalog, relAll, (_) => m.logit)['ndcg_at_10']!;
    grid.add({'l2': l2, 'dev_ndcg_at_10': d});
    if (d > bestScore) {
      bestScore = d;
      bestL2 = l2;
      best = m;
    }
  }
  final model = best!;
  // ---- choose how much popularity to blend in (hybrid), also on dev ----
  final betaGrid = <Map<String, dynamic>>[];
  var beta = 0.0, betaScore = -1.0;
  for (final b in [0.0, 0.25, 0.5, 1.0, 1.5]) {
    final d =
        evaluate(dev, catalog, relAll, (_) => (a, g) => model.logit(a, g) + b * logitOf(pop[g.id]))['ndcg_at_10']!;
    betaGrid.add({'beta': b, 'dev_ndcg_at_10': d});
    if (d > betaScore) {
      betaScore = d;
      beta = b;
    }
  }

  // ---- score the test people once ----
  final methods = <String, Scorer Function(int)>{
    'random': randomScorer,
    'popularity': (_) => (a, g) => pop[g.id],
    'tag_rules': (_) => tagRules,
    'model': (_) => model.logit,
    'hybrid': (_) => (a, g) => model.logit(a, g) + beta * logitOf(pop[g.id]),
  };
  final allRes = {for (final e in methods.entries) e.key: evaluate(test, catalog, relAll, e.value)};
  // Popularity has no data at all on the held-out gifts (they would all tie), so it is left out there.
  final newRes = {
    for (final e in methods.entries)
      if (e.key != 'popularity') e.key: evaluate(test, newGifts, relNew, e.value)
  };
  final trainLoss = model.logLoss(data);

  // ---- what the model learned: the strongest links between different interests ----
  final links = <Map<String, dynamic>>[];
  for (var i = 0; i < 15; i++) {
    for (var j = 0; j < 15; j++) {
      if (i != j)
        links
            .add({'asked': interestNames[i], 'gift': interestNames[j], 'weight': model.w[Feats.interest + i * 15 + j]});
    }
  }
  links.sort((a, b) => (b['weight'] as double).compareTo(a['weight'] as double));
  final diag = [for (var i = 0; i < 15; i++) model.w[Feats.interest + i * 16]];
  final budgetW = [
    for (var b = 0; b < 4; b++) [for (var q = 0; q < 4; q++) r4(model.w[Feats.budget + b * 4 + q])]
  ];

  final results = {
    'catalog_gifts': catalog.length,
    'train_gifts': trainGifts.length,
    'new_gifts': newGifts.length,
    'new_gift_names': [for (final g in newGifts) g.name],
    'people': {'train': nTrain, 'dev': nDev, 'test': nTest},
    'training_examples': data.length,
    'training_positive_share': r4(base),
    'features': Feats.size,
    'l2_grid': grid,
    'chosen_l2': bestL2,
    'beta_grid': betaGrid,
    'chosen_beta': beta,
    'train_log_loss': r4(trainLoss),
    'test_all_gifts': allRes,
    'test_new_gifts': newRes,
    'relevant': {
      'all_gifts': 'true top $relAll of 150 for each person',
      'new_gifts': 'true top $relNew of the 30 held-out gifts'
    },
    'learned_links': [
      for (final l in links.take(8)) {'asked': l['asked'], 'gift': l['gift'], 'weight': r4(l['weight'] as double)}
    ],
    'mean_same_interest_weight': r4(diag.reduce((a, b) => a + b) / 15),
    'budget_weights': budgetW,
    'over_budget_weight': r4(model.w[Feats.over]),
    'not_suitable_weight': r4(model.w[Feats.notSuit]),
  };

  Directory(reportsDir).createSync(recursive: true);
  File('$reportsDir/results.json').writeAsStringSync(const JsonEncoder.withIndent('  ').convert(results) + '\n');
  File('$reportsDir/RESULTS.md').writeAsStringSync(_markdown(results));
  Directory(libDir).createSync(recursive: true);
  File('$libDir/trained.dart').writeAsStringSync(_dart(model, pop, beta, newIds, results));
  stdout.writeln('trained in ${sw.elapsedMilliseconds} ms; l2=$bestL2 beta=$beta; '
      'test NDCG@10 all: model ${allRes['model']!['ndcg_at_10']} vs rules ${allRes['tag_rules']!['ndcg_at_10']} '
      'vs popularity ${allRes['popularity']!['ndcg_at_10']}; hybrid ${allRes['hybrid']!['ndcg_at_10']}');
  stdout
      .writeln('new gifts NDCG@10: model ${newRes['model']!['ndcg_at_10']} rules ${newRes['tag_rules']!['ndcg_at_10']} '
          'hybrid ${newRes['hybrid']!['ndcg_at_10']}');
}

String _pct(dynamic v) => '${((v as double) * 100).toStringAsFixed(1)}%';

String _markdown(Map<String, dynamic> r) {
  final names = {
    'random': 'Random gifts',
    'popularity': 'Most loved gifts overall (popularity)',
    'tag_rules': 'Hand-written tag rules',
    'model': '**Learned content-based model**',
    'hybrid': 'Learned model + popularity (hybrid)',
  };
  String table(Map<String, dynamic> res) {
    final b = StringBuffer(
        '| Method | Top pick is a favourite | Hit@5 | Precision@5 | NDCG@10 | Over budget in top 5 | Unsuitable in top 5 |\n'
        '|---|---|---|---|---|---|---|\n');
    for (final e in names.entries) {
      if (!res.containsKey(e.key)) continue;
      final m = res[e.key] as Map<String, dynamic>;
      b.writeln(
          '| ${e.value} | ${_pct(m['top_pick_is_favourite'])} | ${_pct(m['hit_at_5'])} | ${_pct(m['precision_at_5'])} | '
          '${(m['ndcg_at_10'] as double).toStringAsFixed(3)} | ${_pct(m['over_budget_in_top5'])} | ${_pct(m['unsuitable_in_top5'])} |');
    }
    return b.toString();
  }

  final links = (r['learned_links'] as List).map((l) => '${l['asked']} → ${l['gift']} (${l['weight']})').join(', ');
  return '''# Results (written by `core/bin/train.dart`; do not edit by hand)

${r['catalog_gifts']} gifts: ${r['train_gifts']} used in training, ${r['new_gifts']} held out completely.
Simulated people: ${(r['people'] as Map)['train']} train, ${(r['people'] as Map)['dev']} dev (to choose settings), ${(r['people'] as Map)['test']} test (scored once).
${r['training_examples']} training examples (${_pct(r['training_positive_share'])} loved), ${r['features']} features.
Chosen on dev: L2 = ${r['chosen_l2']}, popularity blend = ${r['chosen_beta']}.

## All 150 gifts (relevant = each test person's true top 10)

${table(r['test_all_gifts'] as Map<String, dynamic>)}
## Only the 30 gifts never seen in training (relevant = true top 5 of those 30)

${table(r['test_new_gifts'] as Map<String, dynamic>)}
Popularity is left out here: it has no data on gifts nobody has seen, so they would all tie. The hybrid equals the model here for the same reason.

## What the model learned

Strongest links between an interest you pick and a gift tagged with a *different* interest: $links.
Average weight for the same interest: ${r['mean_same_interest_weight']}. Weight for "doesn't suit them": ${r['not_suitable_weight']}; per unit over budget: ${r['over_budget_weight']}.
''';
}

String _dart(GiftModel m, List<double> pop, double beta, Set<int> newIds, Map<String, dynamic> r) {
  String list(Iterable<double> xs) => xs.map((x) => x.toStringAsPrecision(8)).join(', ');
  final summary = {
    'test_all_gifts': r['test_all_gifts'],
    'test_new_gifts': r['test_new_gifts'],
    'people': r['people'],
    'training_examples': r['training_examples'],
    'learned_links': r['learned_links'],
    'chosen_l2': r['chosen_l2'],
    'chosen_beta': r['chosen_beta'],
  };
  return '''// Written by core/bin/train.dart. Do not edit by hand.
// ignore_for_file: lines_longer_than_80_chars

/// The trained weights (${m.w.length}).
const trainedWeights = <double>[${list(m.w)}];

/// How often each gift was loved when shown in training (0 data for the 30 held-out gifts: the average).
const giftPopularity = <double>[${list(pop)}];

/// How much popularity to blend into the score (chosen on the dev people).
const popularityBlend = $beta;

/// The 30 gifts held out of training.
const heldOutGiftIds = <int>{${(newIds.toList()..sort()).join(', ')}};

/// The headline results, for the "How it works" tab.
const resultsJson = r\'\'\'${jsonEncode(summary)}\'\'\';
''';
}
