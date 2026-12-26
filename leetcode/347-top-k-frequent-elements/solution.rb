# 347. Top K Frequent Elements: https://leetcode.com/problems/top-k-frequent-elements/
#
# Count each number (a hash), then put each number in a bucket indexed by its count. A count is at most n, so there
# are n + 1 buckets; walking them from the highest count down collects the k most frequent numbers in O(n), with no
# sort. (Sorting by count would be O(n log n); a heap of size k would be O(n log k).)
#
# @param {Integer[]} nums
# @param {Integer} k
# @return {Integer[]}
def top_k_frequent(nums, k)
  counts = Hash.new(0)
  nums.each { |x| counts[x] += 1 }
  buckets = Array.new(nums.size + 1) { [] }
  counts.each { |x, c| buckets[c] << x }
  out = []
  nums.size.downto(1) do |c|
    buckets[c].each do |x|
      out << x
      return out if out.size == k
    end
  end
  out
end
