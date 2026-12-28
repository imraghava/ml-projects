-- Minimax search in its negamax form (a position's score for me is minus its score for you), with alpha-beta
-- pruning: once a move is shown to be worse than one already found, the rest of its replies are skipped. Moves are
-- tried centre-first, which finds good moves early and makes pruning work much better.
local S = {}

S.WIN = 1000000
S.CENTRE_FIRST = { 4, 3, 5, 2, 6, 1, 7 }
S.LEFT_TO_RIGHT = { 1, 2, 3, 4, 5, 6, 7 }

-- Score of the position for the player to move, looking `depth` moves ahead. opts: eval (function), prune
-- (boolean), order (column list), counter (table with field n, counts positions visited).
local function negamax(b, depth, alpha, beta, opts)
  local counter = opts.counter
  counter.n = counter.n + 1
  if b.moves == 42 then return 0 end
  local order = opts.order
  for i = 1, 7 do
    local c = order[i]
    if b.heights[c] < 6 and b:is_winning_move(c) then return S.WIN - b.moves end -- sooner wins score higher
  end
  if depth == 0 then return opts.eval(b) end
  local best = -math.huge
  for i = 1, 7 do
    local c = order[i]
    if b.heights[c] < 6 then
      b:play(c)
      local v = -negamax(b, depth - 1, -beta, -alpha, opts)
      b:undo()
      if v > best then best = v end
      if opts.prune then
        if v > alpha then alpha = v end
        if alpha >= beta then break end
      end
    end
  end
  return best
end
S.negamax = negamax

-- Picks a move. Returns the column, its score, a score for every playable column (exact for the best one; the
-- others are upper bounds when pruning cut them short), and how many positions were visited.
-- opts: depth, eval, prune (default true), order (default centre-first), exact_columns (score every column exactly).
function S.best_move(b, opts)
  local order = opts.order or S.CENTRE_FIRST
  local prune = opts.prune ~= false
  local counter = { n = 1 }
  local sub = { eval = opts.eval, prune = prune, order = order, counter = counter }
  local scores, best, best_col = {}, -math.huge, nil
  for i = 1, 7 do
    local c = order[i]
    if b.heights[c] < 6 and b:is_winning_move(c) then
      scores[c] = S.WIN - b.moves
      return c, scores[c], scores, counter.n
    end
  end
  local alpha = -math.huge
  for i = 1, 7 do
    local c = order[i]
    if b.heights[c] < 6 then
      b:play(c)
      local a = (prune and not opts.exact_columns) and alpha or -math.huge
      local v = -negamax(b, opts.depth - 1, -math.huge, -a, sub)
      b:undo()
      scores[c] = v
      if v > best then best, best_col = v, c end
      if v > alpha then alpha = v end
    end
  end
  return best_col, best, scores, counter.n
end

return S
