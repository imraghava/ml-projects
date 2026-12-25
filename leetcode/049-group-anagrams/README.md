# 49. Group Anagrams (R)

[Problem on LeetCode](https://leetcode.com/problems/group-anagrams/) · NeetCode 150: Arrays & Hashing, #4

**Task:** group the words in `strs` that are anagrams of each other (the same letters, the same number of times), in any order.

**Idea:** sort each word's letters. Anagrams, and only anagrams, give the same sorted string, so it works as a key in a hash map from key to the list of words. In R the hash map is an environment (`new.env(hash = TRUE)`); the key gets a prefix so the empty word still has a valid name.

| | |
|---|---|
| Time | O(n · k log k): n words of up to k letters, each sorted once; map lookups are O(1) on average |
| Space | O(n · k): the map holds every word and its key |

With only lowercase letters you can drop the sort: count the 26 letters of each word and use the counts as the key, which is O(n · k). The brute-force way compares every pair of words, O(n² · k).

**Run the tests** (R 4, no packages):

```bash
Rscript test_solution.R
# no R installed? run it with webR (R in WebAssembly) through the project 18 runner:
#   (cd ../../18-secret-santa && npm ci) && node ../../18-secret-santa/scripts/rscript.mjs test_solution.R
```

The tests cover the three LeetCode examples, empty words, words of different lengths, the same letters with different counts, words that are R keywords (`if`, `for`), 300 random lists checked against a brute-force grouping, and the largest input (10⁴ words of up to 100 letters). They also run in GitHub Actions ([leetcode.yml](../../.github/workflows/leetcode.yml)).
