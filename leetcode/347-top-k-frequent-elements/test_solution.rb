# Tests for 347. Top K Frequent Elements:  ruby test_solution.rb
# (no Ruby installed? run it with ruby.wasm through the project 19 runner: see README)
require_relative "solution"

def check(nums, k, want, label)
  got = top_k_frequent(nums, k)
  raise "#{label}: got #{got.inspect}, want #{want.inspect}" unless got.sort == want.sort
  puts "  ok: #{label}"
end

check([1, 1, 1, 2, 2, 3], 2, [1, 2], "example 1")
check([1], 1, [1], "example 2")
check([1, 2, 1, 2, 1, 2, 3, 1, 3, 2], 2, [1, 2], "example 3")
check([4, 4, 4, 4], 1, [4], "one number repeated")
check([-1, -1, 0, 5, 5, 5], 2, [5, -1], "negative numbers and zero")
check([3, 0, 1, 0], 1, [0], "the answer is 0")
check([1, 2, 3], 3, [1, 2, 3], "k equals the number of distinct values")

# 500 random lists against sorting by count (LeetCode promises the answer is unique, so only keep lists where it is)
rng = Random.new(347)
tested = 0
500.times do
  nums = Array.new(rng.rand(1..40)) { rng.rand(-5..5) }
  counts = nums.tally.sort_by { |_, c| -c }
  k = rng.rand(1..counts.size)
  next if k < counts.size && counts[k - 1][1] == counts[k][1] # tie at the cut: not a valid LeetCode input
  want = counts.first(k).map(&:first)
  got = top_k_frequent(nums, k)
  raise "random case #{nums.inspect} k=#{k}: got #{got.inspect}, want #{want.inspect}" unless got.sort == want.sort
  tested += 1
end
puts "  ok: #{tested} random lists match sorting by count"

# the largest input: 10^5 numbers between -10^4 and 10^4
big = Array.new(100_000) { |i| i.even? ? 7 : rng.rand(-10_000..10_000) }
t = Process.clock_gettime(Process::CLOCK_MONOTONIC)
raise "big input" unless top_k_frequent(big, 1) == [7]
puts "  ok: 10^5 numbers in #{((Process.clock_gettime(Process::CLOCK_MONOTONIC) - t) * 1000).round} ms"
puts "all tests passed"
