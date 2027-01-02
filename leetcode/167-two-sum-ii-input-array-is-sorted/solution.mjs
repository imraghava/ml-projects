// 167. Two Sum II - Input Array Is Sorted
// Two pointers: start at both ends; if the sum is too small move the left one right, if too big move the right one
// left. Returns 1-based indices, as LeetCode asks.
export function twoSum(numbers, target) {
  let i = 0, j = numbers.length - 1;
  while (i < j) {
    const s = numbers[i] + numbers[j];
    if (s === target) return [i + 1, j + 1];
    if (s < target) i++;
    else j--;
  }
  return []; // LeetCode guarantees exactly one answer, so this is never reached on valid input
}
