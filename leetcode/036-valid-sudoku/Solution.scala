/** 36. Valid Sudoku: https://leetcode.com/problems/valid-sudoku/
  *
  * One pass over the 81 cells. Each row, column and 3 x 3 box keeps a 9-bit mask of the digits seen so far; a digit
  * whose bit is already set in its row, column or box makes the board invalid. Empty cells ('.') are skipped.
  */
object Solution:
  def isValidSudoku(board: Array[Array[Char]]): Boolean =
    val rows, cols, boxes = new Array[Int](9)
    var ok = true
    var r = 0
    while ok && r < 9 do
      var c = 0
      while ok && c < 9 do
        val ch = board(r)(c)
        if ch != '.' then
          val bit = 1 << (ch - '1')
          val b = (r / 3) * 3 + c / 3
          if (rows(r) & bit) != 0 || (cols(c) & bit) != 0 || (boxes(b) & bit) != 0 then ok = false
          else
            rows(r) |= bit
            cols(c) |= bit
            boxes(b) |= bit
        c += 1
      r += 1
    ok
