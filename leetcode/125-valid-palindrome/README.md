# 125. Valid Palindrome (Python)

[Problem on LeetCode](https://leetcode.com/problems/valid-palindrome/) · NeetCode 150: Two Pointers, #1

**Task:** after turning upper-case letters into lower case and removing everything that isn't a letter or a digit, does the string read the same forwards and backwards?

**Idea:** two pointers, one at each end. Move a pointer inward past anything that isn't an ASCII letter or digit; when both point at one, compare them ignoring case. One mismatch means no; if the pointers meet, yes. No cleaned copy of the string is built, so the extra space is constant. (`str.isalnum()` alone also accepts letters like `é`; LeetCode's input is ASCII, and the `isascii()` check keeps the rule exact.)

| | |
|---|---|
| Time | O(n) |
| Space | O(1) |

**Run the tests** (Python 3.7+):

```bash
python3 test_solution.py
```

The tests cover LeetCode's three examples, the empty string, punctuation only, digits (`"0P"` is not a palindrome), underscores, a non-ASCII letter, 5,000 random strings checked against a filter-and-reverse answer, and a 200,000-character palindrome. They also run in GitHub Actions.
