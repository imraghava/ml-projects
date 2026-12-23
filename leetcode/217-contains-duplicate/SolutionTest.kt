// Run: kotlinc Solution.kt SolutionTest.kt -include-runtime -d test.jar && java -jar test.jar

fun check(nums: IntArray, expected: Boolean) {
    val got = Solution().containsDuplicate(nums)
    require(got == expected) { "containsDuplicate(${nums.toList()}) = $got, expected $expected" }
}

fun main() {
    check(intArrayOf(1, 2, 3, 1), true)                  // LeetCode example 1
    check(intArrayOf(1, 2, 3, 4), false)                 // example 2
    check(intArrayOf(1, 1, 1, 3, 3, 4, 3, 2, 4, 2), true) // example 3
    check(intArrayOf(7), false)                          // a single number
    check(intArrayOf(-1_000_000_000, 1_000_000_000), false)
    check(intArrayOf(0, -0), true)                       // -0 and 0 are the same Int
    check(IntArray(100_000) { it }, false)               // the largest input, all different
    check(IntArray(100_000) { it } + intArrayOf(99_999), true)
    // agree with a brute-force check on random arrays
    val rnd = java.util.Random(217)
    repeat(500) {
        val a = IntArray(rnd.nextInt(12) + 1) { rnd.nextInt(20) }
        val brute = a.indices.any { i -> (i + 1 until a.size).any { j -> a[i] == a[j] } }
        check(a, brute)
    }
    println("217 Contains Duplicate: all tests passed")
}
