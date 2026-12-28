# 238. Product of Array Except Self (Lua)

[Problem on LeetCode](https://leetcode.com/problems/product-of-array-except-self/) · NeetCode 150: Arrays & Hashing, #7

**Task:** given an array `nums`, return an array where `answer[i]` is the product of every number except `nums[i]`, in O(n) time and without using division.

**Idea:** the product of everything except `nums[i]` is (the product of everything to its left) × (the product of everything to its right). One pass from left to right writes the left products into the answer. A second pass from right to left keeps a running product of the right side and multiplies it in. There is no division, so zeros need no special handling.

| | |
|---|---|
| Time | O(n): two passes over the array |
| Space | O(1) extra besides the output array (two running products) |

**Run the tests** (Lua 5.3 or 5.4):

```bash
lua test_solution.lua
```

The tests cover LeetCode's two examples, two-element arrays, one zero, two zeros, negative numbers, and 300 random arrays checked against a brute-force answer. They also run in GitHub Actions ([leetcode.yml](../../.github/workflows/leetcode.yml)).
