# 128. Longest Consecutive Sequence (C++)

[Problem on LeetCode](https://leetcode.com/problems/longest-consecutive-sequence/) · NeetCode 150: Arrays & Hashing, #9

**Task:** given an unsorted array of integers, return the length of the longest run of consecutive values (like 1, 2, 3, 4), in O(n) time. Duplicates count once.

**Idea:** put every number in a hash set. A number starts a run only if the number just below it is missing, so for each such start, count upward while the next number is in the set. Every number is counted once as the start of a run and at most once more inside one run, so the total work is linear, with no sorting. The set holds `long long` values, so `x - 1` and `x + 1` can't overflow at the ends of `int`.

| | |
|---|---|
| Time | O(n) on average (hash set) |
| Space | O(n) |

**Run the tests** (any C++17 compiler):

```bash
g++ -std=c++17 -O2 -Wall -o /tmp/t128 test_solution.cpp && /tmp/t128
```

The tests cover LeetCode's three examples, an empty array, one number, negative numbers, the ends of `int` (no overflow), 500 random arrays checked against a sort-and-count answer, and 100,000 shuffled numbers in one run. They also run in GitHub Actions.
