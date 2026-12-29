/** Tests for Solution.isValidSudoku: LeetCode's two examples, an empty board, a full solved board, repeats in a row,
  * a column and a box only, and 500 random partial boards checked against a brute-force answer.
  */
object SolutionTest:
  def parse(rows: String*): Array[Array[Char]] = rows.map(_.toCharArray).toArray

  def brute(b: Array[Array[Char]]): Boolean =
    def noRepeat(cells: Seq[Char]) = { val d = cells.filter(_ != '.'); d.distinct.size == d.size }
    (0 until 9).forall(r => noRepeat(b(r).toSeq)) &&
    (0 until 9).forall(c => noRepeat((0 until 9).map(r => b(r)(c)))) &&
    (0 until 9).forall(k => noRepeat(for r <- 0 until 3; c <- 0 until 3 yield b(k / 3 * 3 + r)(k % 3 * 3 + c)))

  var passed = 0
  def check(name: String, got: Boolean, want: Boolean): Unit =
    if got != want then throw AssertionError(s"$name: got $got, want $want")
    passed += 1

  def main(args: Array[String]): Unit =
    val example1 = parse("53..7....", "6..195...", ".98....6.", "8...6...3", "4..8.3..1", "7...2...6", ".6....28.",
                         "...419..5", "....8..79")
    check("example 1", Solution.isValidSudoku(example1), true)
    val example2 = example1.map(_.clone)
    example2(0)(0) = '8' // LeetCode's example 2: two 8s in the top-left box and the first column
    check("example 2", Solution.isValidSudoku(example2), false)
    check("empty board", Solution.isValidSudoku(Array.fill(9, 9)('.')), true)
    val solved = parse("534678912", "672195348", "198342567", "859761423", "426853791", "713924856", "961537284",
                       "287419635", "345286179")
    check("solved board", Solution.isValidSudoku(solved), true)
    val row = Array.fill(9, 9)('.'); row(4)(1) = '7'; row(4)(8) = '7'
    check("repeat in a row only", Solution.isValidSudoku(row), false)
    val col = Array.fill(9, 9)('.'); col(0)(6) = '3'; col(8)(6) = '3'
    check("repeat in a column only", Solution.isValidSudoku(col), false)
    val box = Array.fill(9, 9)('.'); box(3)(3) = '9'; box(5)(5) = '9'
    check("repeat in a box only", Solution.isValidSudoku(box), false)
    val rng = scala.util.Random(36)
    for i <- 1 to 500 do
      val b = solved.map(_.clone)
      for r <- 0 until 9; c <- 0 until 9 if rng.nextDouble() < 0.6 do b(r)(c) = '.'
      if i % 2 == 0 then b(rng.nextInt(9))(rng.nextInt(9)) = ('1' + rng.nextInt(9)).toChar
      check(s"random board $i", Solution.isValidSudoku(b), brute(b))
    println(s"36. Valid Sudoku (Scala): all $passed tests passed")
