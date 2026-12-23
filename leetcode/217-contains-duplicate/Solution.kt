// LeetCode 217. Contains Duplicate: https://leetcode.com/problems/contains-duplicate/
// Remember every number seen so far in a hash set; the first number already in the set is a duplicate.

class Solution {
    fun containsDuplicate(nums: IntArray): Boolean {
        val seen = HashSet<Int>(nums.size * 2)
        for (n in nums) {
            if (!seen.add(n)) return true // add() returns false when n was already there
        }
        return false
    }
}
