# 217. Contains Duplicate (Kotlin)

[Problem on LeetCode](https://leetcode.com/problems/contains-duplicate/) · NeetCode 150: Arrays & Hashing, #1

**Task:** return `true` if any value appears at least twice in the array.

**Idea:** walk through the array once and keep a hash set of the numbers seen so far. `HashSet.add` returns `false` when the number is already in the set, and that's the duplicate. If the loop finishes, every number was different.

| | |
|---|---|
| Time | O(n): one pass, each set operation is O(1) on average |
| Space | O(n): the set holds up to n numbers |

The alternative is to sort and compare neighbours: O(n log n) time and O(1) extra space if sorting in place is allowed.

**Run the tests** (Kotlin compiler on your PATH):

```bash
kotlinc Solution.kt SolutionTest.kt -include-runtime -d test.jar && java -jar test.jar
```

The tests cover the three LeetCode examples, edge cases, the largest input size, and 500 random arrays checked against a brute-force answer. They also run in GitHub Actions ([leetcode.yml](../../.github/workflows/leetcode.yml)).
