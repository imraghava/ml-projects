import assert from "node:assert/strict";
import { twoSum } from "./solution.mjs";

// LeetCode's examples
assert.deepEqual(twoSum([2, 7, 11, 15], 9), [1, 2]);
assert.deepEqual(twoSum([2, 3, 4], 6), [1, 3]);
assert.deepEqual(twoSum([-1, 0], -1), [1, 2]);
// Duplicates and negatives
assert.deepEqual(twoSum([1, 1, 3, 5], 2), [1, 2]);
assert.deepEqual(twoSum([-5, -3, 0, 4, 9], 1), [2, 4]);
assert.deepEqual(twoSum([0, 0, 3, 4], 0), [1, 2]);
// No answer (outside LeetCode's promise)
assert.deepEqual(twoSum([1, 2, 3], 100), []);

// Random arrays with exactly one answer, checked against brute force
let seed = 167;
const rand = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);
for (let t = 0; t < 2000; t++) {
  const n = 2 + Math.floor(rand() * 30);
  const a = Array.from({ length: n }, () => Math.floor(rand() * 200) - 100).sort((x, y) => x - y);
  const sums = new Map();
  for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) {
    const s = a[i] + a[j];
    sums.set(s, (sums.get(s) || []).concat([[i + 1, j + 1]]));
  }
  const unique = [...sums].filter(([, p]) => p.length === 1);
  if (!unique.length) continue;
  const [target, [pair]] = unique[Math.floor(rand() * unique.length)];
  assert.deepEqual(twoSum(a, target), pair);
}

// Large input: 30,000 numbers (LeetCode's limit), answer at the far ends
const big = Array.from({ length: 30000 }, (_, i) => i * 2);
assert.deepEqual(twoSum(big, 59998), [1, 30000]);

console.log("167 Two Sum II: all tests passed");
