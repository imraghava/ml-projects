-- Players: a search player looks `depth` moves ahead with an evaluation function; with probability `random` it plays
-- a random legal column instead (that is how the easy levels make mistakes, and how training games get variety).
local Board = require("connect4.board")
local F = require("connect4.features")
local S = require("connect4.search")

local P = {}

-- The difficulty levels the app offers (all use the learned evaluation unless the page asks for the hand-written one).
P.LEVELS = {
  { id = "beginner", name = "Beginner", depth = 1, random = 0.3 },
  { id = "easy", name = "Easy", depth = 2, random = 0 },
  { id = "medium", name = "Medium", depth = 4, random = 0 },
  { id = "hard", name = "Hard", depth = 6, random = 0 },
  { id = "expert", name = "Expert", depth = 8, random = 0 },
}

function P.level(id)
  for _, l in ipairs(P.LEVELS) do if l.id == id then return l end end
  return nil
end

function P.legal(b)
  local out = {}
  for c = 1, 7 do if b.heights[c] < 6 then out[#out + 1] = c end end
  return out
end

-- Returns column, info { random = bool, score, scores, nodes }.
function P.choose(player, b, rng)
  if player.kind == "random" or (player.random and player.random > 0 and rng:uniform() < player.random) then
    local legal = P.legal(b)
    return legal[rng:int(#legal)], { random = true, nodes = 0 }
  end
  local c, v, scores, n = S.best_move(b, { depth = player.depth, eval = player.eval, exact_columns = player.exact_columns })
  return c, { random = false, score = v, scores = scores, nodes = n }
end

-- Plays one game from an opening (list of columns). Returns the winner (1, 2, or 0 for a draw), the move list, and
-- the positions seen (as copies of the move list) if record is true.
function P.play_game(red, yellow, opening, rng, record)
  local b = Board.from_moves(opening or {})
  local positions = {}
  while true do
    local st = b:status()
    if st ~= 0 then
      return (st == 3) and 0 or st, b.history, positions
    end
    if record then positions[#positions + 1] = F.vector(b) end
    local player = (b:to_move() == 1) and red or yellow
    b:play((P.choose(player, b, rng)))
  end
end

return P
