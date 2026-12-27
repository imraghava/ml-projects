# 271. Encode and Decode Strings (PHP)

[Problem on LeetCode](https://leetcode.com/problems/encode-and-decode-strings/) (Premium; the same problem is free on [NeetCode](https://neetcode.io/problems/string-encode-and-decode)) · NeetCode 150: Arrays & Hashing, #6

**Task:** design `encode`, which turns a list of strings into a single string, and `decode`, which turns it back into the same list. The strings may contain any characters.

**Idea:** a plain separator (a comma, a `#`) fails as soon as a string contains it. So write each string's **length first**: `"neet"` becomes `4#neet`. The decoder reads the digits up to the first `#`, then takes exactly that many bytes, whatever they are, and starts again right after them. A `#` or a digit inside a string is never read as a separator, because the decoder never looks inside a string for one. This is how HTTP chunked transfer and many binary formats frame their data.

| | |
|---|---|
| Time | O(n) for both, where n is the total length of all the strings: each byte is copied once |
| Space | O(n) for the output (plus O(k) digits for k strings) |

The lengths are byte lengths (`strlen`), so multi-byte UTF-8 like `日本語` and emoji round-trip exactly. Escaping the separator (`#` → `##`) also works, but needs a second pass to undo; the length prefix is simpler and never ambiguous.

**Run the tests** (PHP 8.1+, no extensions needed):

```bash
php test_solution.php
```

The tests cover the two examples, the empty list, empty strings, strings full of `#` and digits (`"3#abc"`, `"12#"`), control characters, multi-byte UTF-8, a hand-checked encoding, 2,000 random lists over an alphabet chosen to break separators, and the largest input (200 strings of 200 characters). They also run in GitHub Actions ([leetcode.yml](../../.github/workflows/leetcode.yml)).
