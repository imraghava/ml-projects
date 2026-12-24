/// 1. Two Sum: return the indices of the two numbers that add up to [target].
///
/// One pass with a hash map from value to index: for each number, check whether its complement
/// (target - number) has been seen already; if so, that pair is the answer.
List<int> twoSum(List<int> nums, int target) {
  final seen = <int, int>{}; // value -> index where it was seen
  for (var i = 0; i < nums.length; i++) {
    final j = seen[target - nums[i]];
    if (j != null) return [j, i];
    seen[nums[i]] = i;
  }
  throw ArgumentError('no two numbers add up to $target');
}

/// The brute-force check used by the tests: try every pair, O(n^2).
List<int>? twoSumBrute(List<int> nums, int target) {
  for (var i = 0; i < nums.length; i++) {
    for (var j = i + 1; j < nums.length; j++) {
      if (nums[i] + nums[j] == target) return [i, j];
    }
  }
  return null;
}
