# 242. Valid Anagram (C#)

[Problem on LeetCode](https://leetcode.com/problems/valid-anagram/) · NeetCode 150: Arrays & Hashing, #2

**Task:** return `true` if `t` uses exactly the same letters as `s`, each the same number of times.

**Idea:** if the lengths differ, it can't be an anagram. Otherwise keep 26 counters: add one for each letter of `s` and take one away for each letter of `t`, in the same loop. If every counter ends at zero, the two strings have the same letters.

| | |
|---|---|
| Time | O(n): one pass over both strings, then 26 counters |
| Space | O(1): always 26 counters, however long the strings are |

The alternative is to sort both strings and compare them: O(n log n) time. For the follow-up (any Unicode characters), [`Solution.cs`](Solution.cs) also has `IsAnagramUnicode`, which uses a dictionary keyed by code point, so emoji and accented letters count correctly.

**Run the tests** (.NET 8 SDK):

```bash
dotnet run
```

The tests cover the two LeetCode examples, edge cases, the largest input size (5 × 10⁴ letters), Unicode for the follow-up, and 500 random pairs checked against sorting. They also run in GitHub Actions ([leetcode.yml](../../.github/workflows/leetcode.yml)).
