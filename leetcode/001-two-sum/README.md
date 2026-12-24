# 1. Two Sum (Dart)

[Problem on LeetCode](https://leetcode.com/problems/two-sum/) · NeetCode 150: Arrays & Hashing, #3

**Task:** return the indices of the two numbers in `nums` that add up to `target` (there is exactly one answer, and you can't use the same element twice).

**Idea:** walk through the array once and keep a hash map from each value to the index where you saw it. For each number, the partner you need is `target - number`. If that partner is already in the map, you have the answer; otherwise store the number and move on. Checking before storing is what stops a number from pairing with itself.

| | |
|---|---|
| Time | O(n): one pass, each map lookup and insert is O(1) on average |
| Space | O(n): the map holds up to n numbers |

The brute-force alternative tries every pair: O(n²) time and O(1) space. Sorting with two pointers is O(n log n), but it loses the original indices unless you sort (value, index) pairs.

**Run the tests** (Dart SDK 3):

```bash
dart run solution_test.dart
```

The tests cover the three LeetCode examples, negative numbers, zeros, the largest values (±10⁹), the largest size (10⁴ numbers, with the answer at the very end), and 500 random arrays checked against brute force. They also run in GitHub Actions ([leetcode.yml](../../.github/workflows/leetcode.yml)).
