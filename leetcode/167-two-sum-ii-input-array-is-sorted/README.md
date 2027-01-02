# 167. Two Sum II - Input Array Is Sorted (JavaScript)

[Problem on LeetCode](https://leetcode.com/problems/two-sum-ii-input-array-is-sorted/) · NeetCode 150: Two Pointers, #2

**Task:** the numbers are sorted in non-decreasing order; find the two (at different positions) that add up to the target, and return their 1-based positions. There is exactly one answer, and only constant extra space is allowed.

**Idea:** two pointers, one at each end. If their sum is too small, the only way to grow it is to move the left pointer right; if it is too big, move the right pointer left. Each step rules out one number for good (it can't pair with anything still in range), so the answer is never skipped and the pointers meet after at most n steps. Unlike [Two Sum](../001-two-sum), no hash map is needed, because the order already tells us which way to move.

| | |
|---|---|
| Time | O(n) |
| Space | O(1) |

**Run the tests** (Node 18+):

```bash
node test_solution.mjs
```

The tests cover LeetCode's three examples, duplicates, negatives, zeros, a target with no answer, 2,000 random sorted arrays checked against brute force, and a 30,000-number array. They also run in GitHub Actions.
