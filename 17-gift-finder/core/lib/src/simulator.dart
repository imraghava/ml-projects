import 'dart:math' as math;

import 'catalog.dart';
import 'features.dart';
import 'rng.dart';

/// Simulated gift recipients. There is no public dataset of "these five answers, and the gifts this
/// person loved", so the trainer makes people up. Each person has hidden true tastes; the giver
/// answers the quiz about them, imperfectly. The model only ever sees the answers.
///
/// What the model does NOT see, so it has something to learn and some things it can't learn:
///   * hidden second interests that go with the main ones (coffee people often like reading)
///   * the giver gets an interest wrong 15% of the time, the vibe 25%, the style 30%
///   * a hidden "quality" per gift that everyone feels a bit (what makes some gifts popular)
///   * a budget sweet spot: well over the budget is bad, far under feels cheap
///   * random person-by-gift taste noise
const _related = <List<int>>[
  // cooking  coffee  reading  games  music  fitness  outdoors  travel  tech  art  gardening  movies  fashion  pets  wellness
  [1, 10], // cooking: coffee, gardening
  [0, 2], // coffee: cooking, reading
  [1, 11, 14], // reading: coffee, movies, wellness
  [8, 11], // games: tech, movies
  [8, 11], // music: tech, movies
  [6, 14], // fitness: outdoors, wellness
  [5, 7, 13], // outdoors: fitness, travel, pets
  [6, 9], // travel: outdoors, art (photos, journals)
  [3, 4], // tech: games, music
  [10, 12], // art: gardening, fashion
  [9, 0], // gardening: art, cooking
  [2, 3], // movies: reading, games
  [14, 9], // fashion: wellness, art
  [6, 14], // pets: outdoors, wellness
  [2, 5, 12], // wellness: reading, fitness, fashion
];

/// Hidden quality of every gift: same for everyone, drawn once from a fixed seed.
final List<double> giftQuality = () {
  final r = Rng(2026);
  return [for (var i = 0; i < catalog.length; i++) 0.45 * r.gaussian()];
}();

class Person {
  final int who;
  final List<double> interestWeight; // 15 true weights
  final List<int> mainInterests;
  final int vibe;
  final int style, style2;
  final int budget;
  final List<double> noise; // per gift
  final Answers answers; // what the giver told the quiz
  Person(this.who, this.interestWeight, this.mainInterests, this.vibe, this.style, this.style2, this.budget, this.noise,
      this.answers);

  /// How much this person would love the gift (higher is better). Not visible to any model.
  double utility(Gift g) {
    var u = 0.0;
    if (g.interests.isNotEmpty) {
      var s = 0.0;
      for (final i in g.interests) {
        s += interestWeight[i];
      }
      u += 1.8 * s / math.sqrt(g.interests.length);
    }
    if (g.styles.contains(style)) {
      u += 0.8;
    } else if (g.styles.contains(style2)) {
      u += 0.3;
    }
    if (g.vibes.contains(vibe)) u += 0.4;
    if (!g.suits(who)) u -= 3.0;
    final o = overBudget(g.price, budget);
    if (o > 0) u -= 0.5 + 4.0 * o;
    u -= 1.2 * underBudget(g.price, budget);
    return u + giftQuality[g.id] + noise[g.id];
  }
}

const _whoShare = [0.24, 0.20, 0.24, 0.12, 0.10, 0.10]; // partner, parent, friend, coworker, teen, kid

int _weighted(Rng r, List<double> p) {
  var x = r.nextDouble(), acc = 0.0;
  for (var i = 0; i < p.length; i++) {
    acc += p[i];
    if (x < acc) return i;
  }
  return p.length - 1;
}

Person simulatePerson(Rng r) {
  final who = _weighted(r, _whoShare);
  final n = 1 + _weighted(r, [0.3, 0.45, 0.25]);
  final main = <int>[];
  while (main.length < n) {
    final i = r.nextInt(15);
    if (!main.contains(i)) main.add(i);
  }
  final w = [for (var i = 0; i < 15; i++) 0.08 * r.gaussian()];
  for (final i in main) {
    w[i] = r.uniform(0.6, 1.0);
    for (final j in _related[i]) {
      if (!main.contains(j) && r.chance(0.5)) w[j] = math.max(w[j], r.uniform(0.3, 0.55));
    }
  }
  final vibe = r.nextInt(5);
  final style = r.nextInt(5);
  var style2 = r.nextInt(4);
  if (style2 >= style) style2++;
  final budget = _weighted(r, [0.25, 0.35, 0.28, 0.12]);
  final noise = [for (var i = 0; i < catalog.length; i++) 0.4 * r.gaussian()];

  // The giver's answers: usually right, sometimes not.
  final told = <int>[];
  for (final i in main) {
    var j = i;
    if (r.chance(0.15)) j = r.pick(_related[i]);
    if (!told.contains(j)) told.add(j);
  }
  final toldVibe = r.chance(0.75) ? vibe : r.nextInt(5);
  final x = r.nextDouble();
  final toldStyle = x < 0.7
      ? style
      : x < 0.9
          ? style2
          : r.nextInt(5);
  final answers = Answers(who: who, interests: told, vibe: toldVibe, style: toldStyle, budget: budget);
  return Person(who, w, main, vibe, style, style2, budget, noise, answers);
}

List<Person> simulatePeople(int n, int seed) {
  final r = Rng(seed);
  return [for (var i = 0; i < n; i++) simulatePerson(r)];
}
