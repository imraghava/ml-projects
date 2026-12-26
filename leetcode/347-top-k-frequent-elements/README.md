# 347. Top K Frequent Elements (Ruby)

[Problem on LeetCode](https://leetcode.com/problems/top-k-frequent-elements/) · NeetCode 150: Arrays & Hashing, #5

**Task:** return the `k` numbers that appear most often in `nums`, in any order. The answer is guaranteed to be unique.

**Idea:** count every number with a hash, then drop each number into a bucket numbered by its count. No number can appear more than n times, so there are only n + 1 buckets. Walk them from the highest count down and stop once `k` numbers are collected. This is a bucket sort on the counts, so nothing is ever compared and sorted.

| | |
|---|---|
| Time | O(n): one pass to count, one pass over the counts, one walk over n + 1 buckets |
| Space | O(n): the hash of counts and the buckets |

Sorting the distinct numbers by count is the obvious way, O(n log n). A min-heap of size k gives O(n log k), which wins when k is small and the numbers arrive as a stream. The bucket version is the one that beats the follow-up ("better than O(n log n)").

**Run the tests** (Ruby 3, standard library only):

```bash
ruby test_solution.rb
```

The tests cover the LeetCode examples, a single repeated number, negative numbers and zero, `k` equal to the number of distinct values, 500 random lists checked against sorting by count (keeping the ones with a unique answer), and the largest input (10⁵ numbers). They also run in GitHub Actions ([leetcode.yml](../../.github/workflows/leetcode.yml)).
