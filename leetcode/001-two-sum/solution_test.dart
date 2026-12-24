// Tests for Two Sum, with a tiny runner (no packages needed).
//   dart run solution_test.dart
import 'dart:io';
import 'dart:math';

import 'solution.dart';

var failures = 0;
void check(bool ok, String what) {
  if (!ok) {
    failures++;
    stdout.writeln('FAIL: $what');
  }
}

bool same(List<int> a, List<int> b) => a.length == b.length && a[0] == b[0] && a[1] == b[1];

void main() {
  // The three LeetCode examples.
  check(same(twoSum([2, 7, 11, 15], 9), [0, 1]), 'example 1');
  check(same(twoSum([3, 2, 4], 6), [1, 2]), 'example 2');
  check(same(twoSum([3, 3], 6), [0, 1]), 'example 3: the same value twice');
  // Edge cases.
  check(same(twoSum([-3, 4, 3, 90], 0), [0, 2]), 'negative numbers');
  check(same(twoSum([0, 4, 3, 0], 0), [0, 3]), 'zeros');
  check(same(twoSum([1000000000, -1000000000, 5], 0), [0, 1]), 'largest values');
  var threw = false;
  try {
    twoSum([1, 2], 7);
  } on ArgumentError {
    threw = true;
  }
  check(threw, 'no answer throws');

  // Largest size: 10^4 numbers, answer at the very end.
  final big = List<int>.generate(10000, (i) => i * 2);
  final r = twoSum(big, 19994 + 19998);
  check(same(r, [9997, 9999]), 'n = 10^4, answer at the end: $r');

  // 500 random arrays with exactly one answer, checked against brute force.
  final rnd = Random(1);
  for (var t = 0; t < 500; t++) {
    final n = 2 + rnd.nextInt(60);
    final nums = <int>{};
    while (nums.length < n) {
      nums.add(rnd.nextInt(2001) - 1000);
    }
    final xs = nums.toList();
    final i = rnd.nextInt(n), j = (i + 1 + rnd.nextInt(n - 1)) % n;
    final target = xs[i] + xs[j];
    final got = twoSum(xs, target);
    check(got[0] < got[1] && xs[got[0]] + xs[got[1]] == target, 'random case $t');
    final brute = twoSumBrute(xs, target)!;
    check(xs[brute[0]] + xs[brute[1]] == target, 'brute force agrees on $t');
  }

  stdout.writeln(failures == 0 ? 'all Two Sum tests passed' : '$failures failed');
  if (failures > 0) exit(1);
}
