import 'dart:math' as math;

/// A small deterministic random number generator (SplitMix-style on 32-bit halves), so the
/// simulated data and the training run come out identical on every machine.
class Rng {
  int _a, _b;
  Rng(int seed)
      : _a = (seed * 2654435761 + 1) & 0xFFFFFFFF,
        _b = (seed ^ 0x9E3779B9) & 0xFFFFFFFF {
    for (var i = 0; i < 8; i++) {
      nextU32();
    }
  }

  /// xorshift64-like generator built from two 32-bit words.
  int nextU32() {
    var t = _a ^ ((_a << 11) & 0xFFFFFFFF);
    _a = _b;
    _b = (_b ^ (_b >> 19) ^ (t ^ (t >> 8))) & 0xFFFFFFFF;
    return _b;
  }

  double nextDouble() => nextU32() / 4294967296.0;
  int nextInt(int n) => (nextDouble() * n).floor();
  bool chance(double p) => nextDouble() < p;
  double uniform(double lo, double hi) => lo + (hi - lo) * nextDouble();

  double? _spare;
  double gaussian() {
    final s = _spare;
    if (s != null) {
      _spare = null;
      return s;
    }
    double u, v, q;
    do {
      u = nextDouble() * 2 - 1;
      v = nextDouble() * 2 - 1;
      q = u * u + v * v;
    } while (q >= 1 || q == 0);
    final m = math.sqrt(-2 * math.log(q) / q);
    _spare = v * m;
    return u * m;
  }

  void shuffle<T>(List<T> xs) {
    for (var i = xs.length - 1; i > 0; i--) {
      final j = nextInt(i + 1);
      final t = xs[i];
      xs[i] = xs[j];
      xs[j] = t;
    }
  }

  T pick<T>(List<T> xs) => xs[nextInt(xs.length)];
}
