-- What the evaluation looks at: the 69 lines of four cells. A line is "open" for a player if the other player has no
-- disc in it. A "threat" is an empty cell that would finish an open line of three. Connect Four players know that
-- where a threat sits matters: the first player wants threats on odd rows (1, 3, 5), the second on even rows, because
-- of who is forced to play under them when the board fills up. These are the features the model learns weights for.
local Board = require("connect4.board")

local F = {}
local ROWS, WINDOWS = Board.ROWS, Board.WINDOWS

F.NAMES = {
  "red open twos", "yellow open twos", "red open threes", "yellow open threes",
  "red discs in the centre column", "yellow discs in the centre column",
  "red threats on odd rows", "red threats on even rows", "yellow threats on odd rows", "yellow threats on even rows",
  "red can win right now", "yellow can win right now", "red to move",
}
F.N = #F.NAMES

-- The feature vector, always from red's (the first player's) point of view.
function F.vector(b)
  local cells, heights = b.cells, b.heights
  local x = {}
  for i = 1, F.N do x[i] = 0 end
  local thr1, thr2 = {}, {}
  for wi = 1, #WINDOWS do
    local w = WINDOWS[wi]
    local n1, n2, empty = 0, 0, 0
    for k = 1, 4 do
      local v = cells[w[k]]
      if v == 1 then n1 = n1 + 1 elseif v == 2 then n2 = n2 + 1 else empty = w[k] end
    end
    if n2 == 0 then
      if n1 == 2 then x[1] = x[1] + 1 elseif n1 == 3 then x[3] = x[3] + 1; thr1[empty] = true end
    end
    if n1 == 0 then
      if n2 == 2 then x[2] = x[2] + 1 elseif n2 == 3 then x[4] = x[4] + 1; thr2[empty] = true end
    end
  end
  for r = 1, ROWS do
    local v = cells[3 * ROWS + r]
    if v == 1 then x[5] = x[5] + 1 elseif v == 2 then x[6] = x[6] + 1 end
  end
  for i in pairs(thr1) do
    local c, r = (i - 1) // ROWS + 1, (i - 1) % ROWS + 1
    if r % 2 == 1 then x[7] = x[7] + 1 else x[8] = x[8] + 1 end
    if heights[c] + 1 == r then x[11] = x[11] + 1 end
  end
  for i in pairs(thr2) do
    local c, r = (i - 1) // ROWS + 1, (i - 1) % ROWS + 1
    if r % 2 == 1 then x[9] = x[9] + 1 else x[10] = x[10] + 1 end
    if heights[c] + 1 == r then x[12] = x[12] + 1 end
  end
  x[13] = (b.moves % 2 == 0) and 1 or 0
  return x
end

-- The baseline: hand-picked weights from a widely used Connect Four minimax tutorial, scored for player p:
-- +5 per own open three, +2 per own open two, -4 per opponent open three, +3 per own disc in the centre column.
function F.hand_score(x, p)
  if p == 1 then return 5 * x[3] + 2 * x[1] - 4 * x[4] + 3 * x[5] end
  return 5 * x[4] + 2 * x[2] - 4 * x[3] + 3 * x[6]
end

-- Evaluation functions take a board and return a score for the player to move (bigger = better for them).
function F.hand_eval(b)
  return F.hand_score(F.vector(b), b:to_move())
end

-- The learned model: logistic regression, logit of "red wins" = bias + sum of weight * feature (a draw counts as
-- half a win). For the player to move: the logit if red is to move, minus the logit if yellow is.
function F.logit(model, x)
  local z = model.bias
  local w = model.weights
  for i = 1, F.N do z = z + w[i] * x[i] end
  return z
end

function F.learned_eval(model)
  return function(b)
    local z = F.logit(model, F.vector(b))
    if b.moves % 2 == 0 then return z end
    return -z
  end
end

function F.win_chance(model, b)
  return 1 / (1 + math.exp(-F.logit(model, F.vector(b))))
end

return F
