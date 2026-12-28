-- Built by scripts/build_site.py from lib/connect4/*.lua
package.preload["connect4.json"] = function(...)
-- A small JSON encoder and decoder (the page talks to Lua in JSON). Tables with keys 1..n are arrays; the empty
-- table is encoded as an array unless it carries the marker returned by json.object().
local J = {}
local OBJ = {}

function J.object(t) return setmetatable(t or {}, OBJ) end

local function num(v)
  if math.type and math.type(v) == "integer" then return tostring(v) end
  if v ~= v or v == math.huge or v == -math.huge then return "null" end
  if v == math.floor(v) and math.abs(v) < 1e15 then return string.format("%d", math.floor(v)) end
  return string.format("%.10g", v)
end

local ESC = { ['"'] = '\\"', ["\\"] = "\\\\", ["\n"] = "\\n", ["\r"] = "\\r", ["\t"] = "\\t" }
local function str(s)
  return '"' .. s:gsub('[%c"\\]', function(ch) return ESC[ch] or string.format("\\u%04x", ch:byte()) end) .. '"'
end

local function is_array(t)
  if getmetatable(t) == OBJ then return false end
  local n = 0
  for k in pairs(t) do
    if type(k) ~= "number" or k < 1 or k ~= math.floor(k) then return false end
    n = n + 1
  end
  for i = 1, n do if t[i] == nil then return false end end
  return true
end

local function enc(v, out)
  local t = type(v)
  if t == "nil" then out[#out + 1] = "null"
  elseif t == "boolean" then out[#out + 1] = tostring(v)
  elseif t == "number" then out[#out + 1] = num(v)
  elseif t == "string" then out[#out + 1] = str(v)
  elseif t == "table" then
    if is_array(v) then
      out[#out + 1] = "["
      for i = 1, #v do
        if i > 1 then out[#out + 1] = "," end
        enc(v[i], out)
      end
      out[#out + 1] = "]"
    else
      local keys = {}
      for k in pairs(v) do keys[#keys + 1] = tostring(k) end
      table.sort(keys)
      out[#out + 1] = "{"
      for i, k in ipairs(keys) do
        if i > 1 then out[#out + 1] = "," end
        out[#out + 1] = str(k) .. ":"
        local val = v[k]
        if val == nil then val = v[tonumber(k)] end
        enc(val, out)
      end
      out[#out + 1] = "}"
    end
  else error("cannot encode " .. t) end
end

function J.encode(v)
  local out = {}
  enc(v, out)
  return table.concat(out)
end

function J.decode(s)
  local pos = 1
  local function ws() pos = s:find("[^ \t\r\n]", pos) or #s + 1 end
  local value
  local function err(m) error("JSON: " .. m .. " at character " .. pos) end
  function value()
    ws()
    local ch = s:sub(pos, pos)
    if ch == "{" then
      local t = J.object({})
      pos = pos + 1; ws()
      if s:sub(pos, pos) == "}" then pos = pos + 1; return t end
      while true do
        ws()
        if s:sub(pos, pos) ~= '"' then err("expected a key") end
        local k = value()
        ws()
        if s:sub(pos, pos) ~= ":" then err("expected ':'") end
        pos = pos + 1
        t[k] = value()
        ws()
        local d = s:sub(pos, pos); pos = pos + 1
        if d == "}" then return t end
        if d ~= "," then err("expected ',' or '}'") end
      end
    elseif ch == "[" then
      local t = {}
      pos = pos + 1; ws()
      if s:sub(pos, pos) == "]" then pos = pos + 1; return t end
      while true do
        t[#t + 1] = value()
        ws()
        local d = s:sub(pos, pos); pos = pos + 1
        if d == "]" then return t end
        if d ~= "," then err("expected ',' or ']'") end
      end
    elseif ch == '"' then
      local out, i = {}, pos + 1
      while true do
        local c = s:sub(i, i)
        if c == "" then err("unfinished string") end
        if c == '"' then break end
        if c == "\\" then
          local e = s:sub(i + 1, i + 1)
          local map = { n = "\n", r = "\r", t = "\t", b = "\b", f = "\f", ['"'] = '"', ["\\"] = "\\", ["/"] = "/" }
          if e == "u" then
            local code = tonumber(s:sub(i + 2, i + 5), 16)
            out[#out + 1] = utf8 and utf8.char(code) or string.char(code % 256)
            i = i + 6
          else
            out[#out + 1] = map[e] or err("bad escape")
            i = i + 2
          end
        else
          out[#out + 1] = c
          i = i + 1
        end
      end
      pos = i + 1
      return table.concat(out)
    elseif s:sub(pos, pos + 3) == "true" then pos = pos + 4; return true
    elseif s:sub(pos, pos + 4) == "false" then pos = pos + 5; return false
    elseif s:sub(pos, pos + 3) == "null" then pos = pos + 4; return nil
    else
      local n = s:match("^-?%d+%.?%d*[eE]?[-+]?%d*", pos)
      if not n or n == "" then err("unexpected '" .. ch .. "'") end
      pos = pos + #n
      return tonumber(n)
    end
  end
  local v = value()
  ws()
  if pos <= #s then err("trailing characters") end
  return v
end

return J

end
package.preload["connect4.board"] = function(...)
-- The Connect Four board: 7 columns x 6 rows, row 1 at the bottom. Player 1 (red, "X") moves first, player 2
-- (yellow, "O") second. Cells are a flat array: index = (column - 1) * 6 + row. Plain Lua 5.3/5.4, so the same file
-- runs in native Lua and in Fengari (Lua written in JavaScript) in the browser.
local Board = {}
Board.__index = Board

Board.COLS, Board.ROWS = 7, 6
local COLS, ROWS = 7, 6

function Board.idx(c, r) return (c - 1) * ROWS + r end

function Board.new()
  local b = setmetatable({ cells = {}, heights = {}, moves = 0, history = {} }, Board)
  for i = 1, COLS * ROWS do b.cells[i] = 0 end
  for c = 1, COLS do b.heights[c] = 0 end
  return b
end

-- Builds a board from a list of columns played, e.g. {4, 4, 3}. Returns nil and a reason if a move is illegal.
function Board.from_moves(list)
  local b = Board.new()
  for i, c in ipairs(list) do
    if not b:can_play(c) then return nil, "column " .. tostring(c) .. " is not playable at move " .. i end
    if b:is_winning_move(c) and i < #list then return nil, "the game was already won at move " .. i end
    b:play(c)
  end
  return b
end

function Board:copy()
  local b = Board.new()
  for _, c in ipairs(self.history) do b:play(c) end
  return b
end

function Board:to_move() return (self.moves % 2 == 0) and 1 or 2 end
function Board:can_play(c) return type(c) == "number" and c >= 1 and c <= COLS and c == math.floor(c) and self.heights[c] < ROWS end
function Board:is_full() return self.moves == COLS * ROWS end
function Board:get(c, r) return self.cells[(c - 1) * ROWS + r] end

function Board:play(c)
  local r = self.heights[c] + 1
  self.heights[c] = r
  self.cells[(c - 1) * ROWS + r] = self:to_move()
  self.moves = self.moves + 1
  self.history[self.moves] = c
  return r
end

function Board:undo()
  local c = self.history[self.moves]
  local r = self.heights[c]
  self.cells[(c - 1) * ROWS + r] = 0
  self.heights[c] = r - 1
  self.history[self.moves] = nil
  self.moves = self.moves - 1
  return c
end

-- Would the player to move connect four by dropping a disc in column c?
local DIRS = { { 1, 0 }, { 0, 1 }, { 1, 1 }, { 1, -1 } }
function Board:is_winning_move(c)
  if self.heights[c] >= ROWS then return false end
  local p, r, cells = self:to_move(), self.heights[c] + 1, self.cells
  for _, d in ipairs(DIRS) do
    local dc, dr, n = d[1], d[2], 1
    for s = -1, 1, 2 do
      local cc, rr = c + s * dc, r + s * dr
      while cc >= 1 and cc <= COLS and rr >= 1 and rr <= ROWS and cells[(cc - 1) * ROWS + rr] == p do
        n = n + 1
        cc, rr = cc + s * dc, rr + s * dr
      end
    end
    if n >= 4 then return true end
  end
  return false
end

-- The four cells of the winning line through the last move, or nil.
function Board:winning_line()
  if self.moves == 0 then return nil end
  local c = self.history[self.moves]
  local r = self.heights[c]
  local p = self.cells[(c - 1) * ROWS + r]
  for _, d in ipairs(DIRS) do
    local line = { { c, r } }
    for s = -1, 1, 2 do
      local cc, rr = c + s * d[1], r + s * d[2]
      while cc >= 1 and cc <= COLS and rr >= 1 and rr <= ROWS and self.cells[(cc - 1) * ROWS + rr] == p do
        line[#line + 1] = { cc, rr }
        cc, rr = cc + s * d[1], rr + s * d[2]
      end
    end
    if #line >= 4 then return line, p end
  end
  return nil
end

-- 0 = game goes on, 1 or 2 = that player has four in a row, 3 = draw (board full).
function Board:status()
  local _, p = self:winning_line()
  if p then return p end
  if self:is_full() then return 3 end
  return 0
end

-- Every line of four cells on the board (69 of them): 24 horizontal, 21 vertical, 24 diagonal.
local windows = {}
for c = 1, COLS do
  for r = 1, ROWS do
    for _, d in ipairs(DIRS) do
      local ec, er = c + 3 * d[1], r + 3 * d[2]
      if ec >= 1 and ec <= COLS and er >= 1 and er <= ROWS then
        local w = {}
        for k = 0, 3 do w[k + 1] = Board.idx(c + k * d[1], r + k * d[2]) end
        windows[#windows + 1] = w
      end
    end
  end
end
Board.WINDOWS = windows

return Board

end
package.preload["connect4.rng"] = function(...)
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

end
package.preload["connect4.features"] = function(...)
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

end
package.preload["connect4.search"] = function(...)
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

end
package.preload["connect4.players"] = function(...)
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

end
package.preload["connect4.app"] = function(...)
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

end
return require("connect4.app")
