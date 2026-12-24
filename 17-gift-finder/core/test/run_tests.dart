// The core's tests, with a tiny runner (no test package, so they also run without pub.dev).
//   dart run test/run_tests.dart
import 'dart:io';
import 'dart:math' as math;

import '../lib/gift_core.dart';
import '../lib/src/rng.dart';
import '../lib/src/simulator.dart';

var _passed = 0, _failed = 0;

void check(bool ok, String what) {
  if (!ok) throw StateError(what);
}

void test(String name, void Function() body) {
  try {
    body();
    _passed++;
    stdout.writeln('  ok   $name');
  } catch (e) {
    _failed++;
    stdout.writeln('  FAIL $name: $e');
  }
}

void main() {
  test('the catalog has 150 well-formed gifts', () {
    check(catalog.length == 150, 'got ${catalog.length}');
    final names = <String>{};
    for (final g in catalog) {
      check(names.add(g.name), 'duplicate ${g.name}');
      check(g.price > 0 && g.price <= 300, '${g.name} price');
      check(g.styles.isNotEmpty && g.vibes.isNotEmpty && g.who.isNotEmpty, '${g.name} tags');
      check(g.interests.length <= 3, '${g.name} interests');
    }
    for (var i = 0; i < 15; i++) {
      check(catalog.where((g) => g.interests.contains(i)).length >= 8, 'interest $i has too few gifts');
    }
    check(catalog.where((g) => g.suits(5)).length >= 12, 'too few gifts for kids');
  });

  test('features stay inside the weight vector and include the bias', () {
    final r = Rng(1);
    for (var n = 0; n < 500; n++) {
      final p = simulatePerson(r);
      final f = features(p.answers, catalog[r.nextInt(150)]);
      check(f.idx.every((i) => i >= 0 && i < Feats.size), 'index out of range');
      check(f.idx.contains(Feats.bias), 'no bias');
      check(f.idx.length == f.val.length, 'lengths');
    }
  });

  test('budget helpers: over and under the budget', () {
    check(overBudget(40, 1) == 0 && underBudget(40, 1) == 0, 'within budget');
    check((overBudget(75, 1) - 0.5).abs() < 1e-9, 'over by half');
    check((underBudget(20, 2) - 0.6).abs() < 1e-9, 'under');
    check(underBudget(5, 0) == 0, 'nothing is too cheap for "under \$25"');
    check(priceBucket(24.99) == 0 && priceBucket(25) == 1 && priceBucket(100) == 3, 'buckets');
  });

  test('the random number generator is deterministic', () {
    final a = Rng(42), b = Rng(42);
    for (var i = 0; i < 100; i++) {
      check(a.nextU32() == b.nextU32(), 'differs at $i');
    }
    final g = [for (var i = 0; i < 20000; i++) Rng(7 + i).gaussian()];
    final mean = g.reduce((x, y) => x + y) / g.length;
    check(mean.abs() < 0.05, 'gaussian mean $mean');
  });

  test('logistic regression learns a simple rule from scratch', () {
    // Coffee answers love coffee gifts; nothing else matters.
    final r = Rng(3);
    final data = <Example>[];
    for (var n = 0; n < 6000; n++) {
      final i = r.chance(0.5) ? 1 : r.nextInt(15);
      final a = Answers(who: 2, interests: [i], vibe: 0, style: 0, budget: 3);
      final g = catalog[r.nextInt(150)];
      data.add(Example(a, g, i == 1 && g.interests.contains(1)));
    }
    final m = GiftModel.train(data, epochs: 5);
    final a = Answers(who: 2, interests: [1], vibe: 0, style: 0, budget: 3);
    final coffee = catalog.firstWhere((g) => g.name == 'Pour-over coffee kit');
    final yoga = catalog.firstWhere((g) => g.name.contains('yoga mat'));
    check(m.prob(a, coffee) > 0.8, 'coffee ${m.prob(a, coffee)}');
    check(m.prob(a, yoga) < 0.1, 'yoga ${m.prob(a, yoga)}');
    check(m.logLoss(data) < 0.1, 'loss ${m.logLoss(data)}');
  });

  test('ranking metrics on a hand-made example', () {
    final ranked = catalog.take(5).toList(); // ids 0..4
    check(hitAtK(ranked, {4}, 5) == 1 && hitAtK(ranked, {9}, 5) == 0, 'hit');
    check(precisionAtK(ranked, {0, 2, 9}, 5) == 0.4, 'precision');
    check((ndcgAtK(ranked, {0: 1.0, 1: 0.5}, 10) - 1).abs() < 1e-12, 'perfect ndcg');
    final swapped = [ranked[1], ranked[0]];
    final want = (0.5 + 1 / (math.log(3) / math.ln2)) / (1 + 0.5 / (math.log(3) / math.ln2));
    check((ndcgAtK(swapped, {0: 1.0, 1: 0.5}, 10) - want).abs() < 1e-12, 'swapped ndcg');
  });

  test('the shipped model has the right shape and learned sensible signs', () {
    check(trainedWeights.length == Feats.size, 'weights');
    check(giftPopularity.length == catalog.length, 'popularity');
    check(heldOutGiftIds.length == 30, 'held-out gifts');
    final m = GiftModel(List.of(trainedWeights));
    check(m.w[Feats.notSuit] < -2, 'not-suitable should be strongly negative');
    check(m.w[Feats.over] < -2, 'over budget should be strongly negative');
    for (var i = 0; i < 15; i++) {
      check(m.w[Feats.interest + i * 16] > 1, 'same-interest weight ${interestNames[i]}');
    }
  });

  test('recommendations respect who it is for and the budget', () {
    final f = GiftFinder.trained();
    final kid = f.recommend(const Answers(who: 5, interests: [3, 9], vibe: 3, style: 1, budget: 1));
    check(kid.length == 6, 'six gifts');
    check(kid.every((r) => r.gift.suits(5)), 'a gift for a kid that does not suit kids');
    final cheap = f.recommend(const Answers(who: 3, interests: [1], vibe: 4, style: 0, budget: 0));
    // The model learned that a little over budget is fine but a lot is not (as the simulated people feel).
    check(cheap.every((r) => r.gift.price <= 30), 'well over a \$25 budget: ${cheap.map((r) => r.gift.name)}');
    check(cheap.first.gift.interests.contains(1), 'a coffee lover should get a coffee gift first');
  });

  test('reasons explain the top gift in plain words', () {
    final f = GiftFinder.trained();
    const a = Answers(who: 0, interests: [1, 2], vibe: 0, style: 4, budget: 1);
    final top = f.recommend(a).first;
    check(top.reasons.any((s) => s.startsWith('Loves')), '${top.reasons}');
    check(top.reasons.contains('In your budget'), '${top.reasons}');
    check(top.match >= 1 && top.match <= 99, 'match ${top.match}');
  });

  test('scores are ordered best first', () {
    final f = GiftFinder.trained();
    final r = Rng(11);
    for (var n = 0; n < 50; n++) {
      final recs = f.recommend(simulatePerson(r).answers, k: 10);
      for (var i = 1; i < recs.length; i++) {
        check(recs[i - 1].score >= recs[i].score, 'not sorted');
      }
    }
  });

  test('the simulator: givers sometimes get the interests wrong, as designed', () {
    final people = simulatePeople(3000, 8);
    var wrong = 0, total = 0;
    for (final p in people) {
      for (final i in p.answers.interests) {
        total++;
        if (!p.mainInterests.contains(i)) wrong++;
      }
    }
    final share = wrong / total;
    check(share > 0.08 && share < 0.22, 'wrong-interest share $share');
  });

  stdout.writeln('$_passed passed, $_failed failed');
  if (_failed > 0) exit(1);
}
