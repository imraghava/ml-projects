# 36. Valid Sudoku (Scala)

[Problem on LeetCode](https://leetcode.com/problems/valid-sudoku/) · NeetCode 150: Arrays & Hashing, #8

**Task:** given a partly filled 9 × 9 Sudoku board, say whether the filled cells break a rule: no digit twice in a row, in a column, or in one of the nine 3 × 3 boxes. The board doesn't have to be solvable.

**Idea:** walk the 81 cells once. Keep one 9-bit number per row, per column and per box, with bit `d` set once digit `d` has been seen there. The box of cell `(r, c)` is `(r / 3) * 3 + c / 3`. If a digit's bit is already set in its row, column or box, the board is invalid; otherwise set the three bits and go on. Bit masks are a small, fast stand-in for 27 hash sets.

| | |
|---|---|
| Time | O(1): always 81 cells (O(n²) for an n × n board) |
| Space | O(1): 27 integers |

**Run the tests** (Java 17+ and Scala 3; `scalac`/`scala` from any Scala 3 install, or the compiler jars as in [leetcode.yml](../../.github/workflows/leetcode.yml)):

```bash
scalac -d /tmp/out Solution.scala SolutionTest.scala && scala -cp /tmp/out SolutionTest
```

The tests cover LeetCode's two examples, an empty board, a fully solved board, a repeat in only a row, only a column and only a box, and 500 random partial boards (half with one random digit dropped in) checked against a brute-force answer. They also run in GitHub Actions.
