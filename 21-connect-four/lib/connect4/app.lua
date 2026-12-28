-- What the page calls: one JSON request in, one JSON answer out. The page only draws; every rule, search and
-- prediction happens here, in Lua.
local Board = require("connect4.board")
local F = require("connect4.features")
local S = require("connect4.search")
local P = require("connect4.players")
local Rng = require("connect4.rng")
local J = require("connect4.json")

local App = { model = nil }

local function board_of(req)
  local b, err = Board.from_moves(req.moves or {})
  if not b then error(err) end
  return b
end

local function eval_of(name)
  if name == "hand" then return F.hand_eval end
  return F.learned_eval(App.model)
end

-- Describes a search score for the player to move: a forced win or loss within the search horizon, or a chance.
local function describe(score, moves_now, prob_scale)
  if score >= S.WIN - 42 then
    return { kind = "win", plies = (S.WIN - score) - moves_now + 1 }
  elseif score <= -(S.WIN - 42) then
    return { kind = "loss", plies = (S.WIN + score) - moves_now + 1 }
  end
  local d = { kind = "eval", score = score }
  if prob_scale then d.chance = 1 / (1 + math.exp(-score)) end
  return d
end

local function position(b)
  local line, winner = b:winning_line()
  local st = b:status()
  local x = F.vector(b)
  return {
    moves = b.history, to_move = b:to_move(), status = st,
    line = line and (function() local t = {} for i, c in ipairs(line) do t[i] = { c[1], c[2] } end return t end)() or {},
    winner = winner or 0,
    red_chance = (st == 0) and F.win_chance(App.model, b) or ((st == 1) and 1 or (st == 2 and 0 or 0.5)),
    features = x, hand = { red = F.hand_score(x, 1), yellow = F.hand_score(x, 2) },
  }
end

local handlers = {}

function handlers.init(req)
  App.model = { bias = req.model.bias, weights = req.model.weights }
  local levels = {}
  for i, l in ipairs(P.LEVELS) do levels[i] = { id = l.id, name = l.name, depth = l.depth, random = l.random } end
  return { levels = levels, features = F.NAMES, lua = _VERSION }
end

function handlers.position(req)
  return position(board_of(req))
end

-- The AI's move for the current position. req: moves, level, eval ("learned" or "hand"), seed.
function handlers.move(req)
  local b = board_of(req)
  if b:status() ~= 0 then error("the game is over") end
  local lv = P.level(req.level or "medium") or P.level("medium")
  local ev = req.eval == "hand" and "hand" or "learned"
  local rng = Rng.new(req.seed or 1)
  local player = { kind = "search", depth = req.depth or lv.depth, eval = eval_of(ev), random = lv.random, exact_columns = req.exact }
  local c, info = P.choose(player, b, rng)
  local cols = J.object({})
  if info.scores then
    for col, v in pairs(info.scores) do cols[tostring(col)] = describe(v, b.moves, ev == "learned") end
  end
  local before = b.moves
  b:play(c)
  return {
    column = c, random = info.random, nodes = info.nodes, depth = player.depth, eval = ev,
    verdict = info.score and describe(info.score, before, ev == "learned") or J.object({}), columns = cols,
    position = position(b),
  }
end

-- How many positions plain minimax, alpha-beta, and alpha-beta with centre-first ordering visit to choose a move.
function handlers.race(req)
  local b = board_of(req)
  local d = math.max(1, math.min(req.depth or 5, 8))
  local ev = eval_of("learned")
  local out = { depth = d }
  for _, m in ipairs({
    { "minimax", false, S.CENTRE_FIRST }, { "alphabeta", true, S.LEFT_TO_RIGHT }, { "ordered", true, S.CENTRE_FIRST },
  }) do
    if m[1] ~= "minimax" or d <= (req.minimax_max or 5) then
      local col, v, _, n = S.best_move(b, { depth = d, eval = ev, prune = m[2], order = m[3] })
      out[m[1]] = { nodes = n, column = col, score = v }
    end
  end
  return out
end

function App.handle(text)
  local ok, res = pcall(function()
    local req = J.decode(text)
    local h = handlers[req.op or ""]
    if not h then error("unknown request '" .. tostring(req.op) .. "'") end
    if req.op ~= "init" and not App.model then error("the model is not loaded yet") end
    return h(req)
  end)
  if ok then return J.encode({ ok = res }) end
  return J.encode({ error = tostring(res) })
end

return App
