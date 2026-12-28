-- Logistic regression trained with Newton's method (iteratively reweighted least squares), written from scratch.
-- Labels may be 0, 0.5 or 1 (a draw is half a win); features are standardised first and the L2 penalty applies to
-- the standardised weights, not the bias.
local L = {}

local function solve(A, b)
  local n = #b
  local M = {}
  for i = 1, n do
    M[i] = {}
    for j = 1, n do M[i][j] = A[i][j] end
    M[i][n + 1] = b[i]
  end
  for col = 1, n do
    local piv = col
    for r = col + 1, n do if math.abs(M[r][col]) > math.abs(M[piv][col]) then piv = r end end
    M[col], M[piv] = M[piv], M[col]
    local d = M[col][col]
    for r = 1, n do
      if r ~= col then
        local f = M[r][col] / d
        if f ~= 0 then for k = col, n + 1 do M[r][k] = M[r][k] - f * M[col][k] end end
      end
    end
  end
  local x = {}
  for i = 1, n do x[i] = M[i][n + 1] / M[i][i] end
  return x
end

local function sigmoid(z) return 1 / (1 + math.exp(-z)) end
L.sigmoid = sigmoid

function L.standardise(X)
  local n, d = #X, #X[1]
  local mean, sd = {}, {}
  for j = 1, d do
    local s = 0
    for i = 1, n do s = s + X[i][j] end
    mean[j] = s / n
    local v = 0
    for i = 1, n do v = v + (X[i][j] - mean[j]) ^ 2 end
    sd[j] = math.sqrt(v / n)
    if sd[j] < 1e-9 then sd[j] = 1 end
  end
  return mean, sd
end

-- Returns { bias, weights } on the original (unstandardised) feature scale.
function L.fit(X, y, lambda, iters)
  local n, d = #X, #X[1]
  local mean, sd = L.standardise(X)
  local Z = {}
  for i = 1, n do
    local row = { 1 }
    for j = 1, d do row[j + 1] = (X[i][j] - mean[j]) / sd[j] end
    Z[i] = row
  end
  local p = d + 1
  local w = {}
  for j = 1, p do w[j] = 0 end
  for _ = 1, iters or 25 do
    local H, g = {}, {}
    for a = 1, p do H[a] = {}; for c = 1, p do H[a][c] = 0 end; g[a] = 0 end
    for i = 1, n do
      local z, row = 0, Z[i]
      for j = 1, p do z = z + w[j] * row[j] end
      local mu = sigmoid(z)
      local r, s = mu - y[i], mu * (1 - mu)
      for a = 1, p do
        local ra = row[a]
        g[a] = g[a] + r * ra
        local Ha, sra = H[a], s * ra
        for c = a, p do Ha[c] = Ha[c] + sra * row[c] end
      end
    end
    for a = 1, p do for c = 1, a - 1 do H[a][c] = H[c][a] end end
    for a = 2, p do H[a][a] = H[a][a] + lambda; g[a] = g[a] + lambda * w[a] end
    local step = solve(H, g)
    local biggest = 0
    for j = 1, p do
      w[j] = w[j] - step[j]
      biggest = math.max(biggest, math.abs(step[j]))
    end
    if biggest < 1e-10 then break end
  end
  local weights, bias = {}, w[1]
  for j = 1, d do
    weights[j] = w[j + 1] / sd[j]
    bias = bias - weights[j] * mean[j]
  end
  return { bias = bias, weights = weights }
end

function L.predict(model, x)
  local z = model.bias
  for j = 1, #x do z = z + model.weights[j] * x[j] end
  return sigmoid(z)
end

-- Mean log loss (cross-entropy) in bits per position.
function L.log_loss(probs, y)
  local s = 0
  for i = 1, #y do
    local p = math.min(math.max(probs[i], 1e-12), 1 - 1e-12)
    s = s - (y[i] * math.log(p) + (1 - y[i]) * math.log(1 - p))
  end
  return s / #y / math.log(2)
end

return L
