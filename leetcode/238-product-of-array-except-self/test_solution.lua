-- Tests for solution.lua.   lua test_solution.lua   (from this folder)
package.path = "./?.lua;" .. package.path
local M = require("solution")

local function same(a, b)
  if #a ~= #b then return false end
  for i = 1, #a do if a[i] ~= b[i] then return false end end
  return true
end

local function brute(nums)
  local out = {}
  for i = 1, #nums do
    local p = 1
    for j = 1, #nums do if j ~= i then p = p * nums[j] end end
    out[i] = p
  end
  return out
end

local cases = {
  { { 1, 2, 3, 4 }, { 24, 12, 8, 6 } },      -- LeetCode example 1
  { { -1, 1, 0, -3, 3 }, { 0, 0, 9, 0, 0 } }, -- LeetCode example 2
  { { 2, 3 }, { 3, 2 } },
  { { 0, 0, 5 }, { 0, 0, 0 } },              -- two zeros: every product is 0
  { { 0, 4, 5 }, { 20, 0, 0 } },             -- one zero
  { { -2, -3, 4 }, { -12, -8, 6 } },
}
local failed = 0
for i, c in ipairs(cases) do
  local got = M.product_except_self(c[1])
  if not same(got, c[2]) then failed = failed + 1; print("FAIL case " .. i .. ": " .. table.concat(got, ",")) end
end
-- random arrays against the brute-force answer (values -3..3, like LeetCode's -30..30 but small enough to stay exact)
local seed = 12345
local function rnd(n) seed = (seed * 1103515245 + 12345) % 2147483648; return seed % n end
for t = 1, 300 do
  local nums = {}
  for i = 1, 2 + rnd(9) do nums[i] = rnd(7) - 3 end
  if not same(M.product_except_self(nums), brute(nums)) then failed = failed + 1; print("FAIL random " .. t) end
end
print(string.format("%d of %d checks passed", #cases + 300 - failed, #cases + 300))
if failed > 0 then os.exit(1) end
