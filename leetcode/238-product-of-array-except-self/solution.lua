-- 238. Product of Array Except Self
-- answer[i] = product of every number except nums[i], in O(n) time, without division.
-- First pass: answer[i] = product of everything to the left of i. Second pass, right to left: multiply in a running
-- product of everything to the right of i.
local M = {}

function M.product_except_self(nums)
  local n, answer = #nums, {}
  local left = 1
  for i = 1, n do
    answer[i] = left
    left = left * nums[i]
  end
  local right = 1
  for i = n, 1, -1 do
    answer[i] = answer[i] * right
    right = right * nums[i]
  end
  return answer
end

return M
