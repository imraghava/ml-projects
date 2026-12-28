-- Park-Miller "minimal standard" random numbers (16807 * seed mod 2^31 - 1). Done in floating point, which is exact
-- here (products stay below 2^53), because Fengari's integers are 32-bit: native Lua and the browser give the same
-- sequence.
local Rng = {}
Rng.__index = Rng

function Rng.new(seed)
  local s = math.floor(seed) % 2147483647
  if s <= 0 then s = s + 2147483646 end
  return setmetatable({ s = s + 0.0 }, Rng)
end

function Rng:next()
  self.s = (self.s * 16807.0) % 2147483647.0
  return self.s
end

function Rng:uniform() return self:next() / 2147483647.0 end
-- A whole number from 1 to n.
function Rng:int(n) return math.floor(self:uniform() * n) + 1 end

return Rng
