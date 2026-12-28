-- Tests for the Connect Four core. Run them in native Lua and in Fengari (the Lua the browser runs):
--     lua tests/run_tests.lua                 (from the project folder)
--     node scripts/lua.mjs tests/run_tests.lua
package.path = "lib/?.lua;" .. package.path
local Board = require("connect4.board")
local F = require("connect4.features")
local S = require("connect4.search")
local P = require("connect4.players")
local Rng = require("connect4.rng")
local L = require("connect4.logreg")
local J = require("connect4.json")
local App = require("connect4.app")

local passed, failed = 0, 0
local function test(name, fn)
  local ok, err = pcall(fn)
  if ok then passed = passed + 1; print("ok   " .. name)
  else failed = failed + 1; print("FAIL " .. name .. ": " .. tostring(err)) end
end
local function eq(a, b, msg) if a ~= b then error((msg or "") .. " expected " .. tostring(b) .. ", got " .. tostring(a), 2) end end

local TEST_MODEL = { bias = 0.1, weights = { 0.05, -0.05, 0.3, -0.3, 0.1, -0.1, 0.6, 0.2, -0.2, -0.6, 2, -2, 0.1 } }

test("the board has 69 lines of four", function() eq(#Board.WINDOWS, 69) end)

test("vertical, horizontal and both diagonal wins are found", function()
  eq(Board.from_moves({ 1, 2, 1, 2, 1, 2, 1 }):status(), 1, "vertical")
  eq(Board.from_moves({ 1, 1, 2, 2, 3, 3, 4 }):status(), 1, "horizontal")
  eq(Board.from_moves({ 1, 2, 2, 3, 3, 4, 3, 4, 4, 7, 4 }):status(), 1, "diagonal /")
  eq(Board.from_moves({ 7, 6, 6, 5, 5, 4, 5, 4, 4, 1, 4 }):status(), 1, "diagonal \\")
  eq(Board.from_moves({ 1, 2, 1, 2, 1, 2, 7, 2 }):status(), 2, "yellow wins")
  eq(Board.from_moves({ 1, 2, 1, 2, 1, 2 }):status(), 0, "not yet")
  local line = Board.from_moves({ 1, 1, 2, 2, 3, 3, 4 }):winning_line()
  eq(#line, 4, "line length")
end)

test("illegal move lists are refused", function()
  assert(Board.from_moves({ 1, 1, 1, 1, 1, 1 }))
  local b, err = Board.from_moves({ 1, 1, 1, 1, 1, 1, 1 })
  assert(b == nil and err:find("not playable"))
  b, err = Board.from_moves({ 1, 2, 1, 2, 1, 2, 1, 3 })
  assert(b == nil and err:find("already won"))
  assert(Board.from_moves({ 8 }) == nil and Board.from_moves({ 0 }) == nil and Board.from_moves({ 2.5 }) == nil)
end)

test("play and undo restore the board exactly", function()
  local b = Board.from_moves({ 4, 3, 4, 5 })
  local before = table.concat(b.cells, ",")
  b:play(2); b:play(2); b:undo(); b:undo()
  eq(table.concat(b.cells, ","), before)
  eq(b.moves, 4)
end)

test("Park-Miller random numbers give the published check value", function()
  local r = Rng.new(1)
  local v
  for _ = 1, 10000 do v = r:next() end
  eq(v, 1043618065)
end)

test("features count lines, threats by row and who can win now", function()
  local x = F.vector(Board.from_moves({ 4, 1, 4, 1, 4 })) -- red has three in the centre column; yellow to move
  eq(x[5], 3, "red centre discs")
  eq(x[3], 1, "red open threes")
  eq(x[8], 1, "red threats on even rows (row 4)")
  eq(x[7], 0, "red threats on odd rows")
  eq(x[11], 1, "red can win right now")
  eq(x[12], 0, "yellow can win right now")
  eq(x[13], 0, "red to move")
  local e = F.vector(Board.new())
  for i = 1, 12 do eq(e[i], 0, F.NAMES[i]) end
  eq(e[13], 1)
end)

test("the hand-written score matches its published weights", function()
  local x = F.vector(Board.from_moves({ 4, 1, 4, 1, 4 }))
  eq(F.hand_score(x, 1), 5 * x[3] + 2 * x[1] - 4 * x[4] + 3 * x[5])
end)

test("search takes a win and blocks a loss", function()
  local b = Board.from_moves({ 1, 2, 1, 2, 1 })        -- yellow to move must block column 1
  eq((S.best_move(b, { depth = 4, eval = F.hand_eval })), 1, "block")
  b = Board.from_moves({ 1, 2, 1, 2, 1, 3 })           -- red to move wins in column 1
  local c, v = S.best_move(b, { depth = 4, eval = F.hand_eval })
  eq(c, 1, "win"); assert(v > S.WIN - 42)
end)

test("alpha-beta returns minimax's move and score, visiting fewer positions", function()
  local ev = F.learned_eval(TEST_MODEL)
  for _, ms in ipairs({ {}, { 4 }, { 4, 4, 3 }, { 3, 4, 5, 4, 4 }, { 1, 7, 2, 6 } }) do
    for d = 1, 4 do
      local b = Board.from_moves(ms)
      local c1, v1, _, n1 = S.best_move(b, { depth = d, eval = ev, prune = false })
      local c2, v2, _, n2 = S.best_move(b, { depth = d, eval = ev })
      local _, v3 = S.best_move(b, { depth = d, eval = ev, order = S.LEFT_TO_RIGHT })
      eq(c2, c1, "move"); assert(math.abs(v1 - v2) < 1e-9 and math.abs(v1 - v3) < 1e-9, "score")
      assert(n2 <= n1, "nodes")
    end
  end
end)

test("logistic regression recovers known weights", function()
  local r = Rng.new(7)
  local X, y = {}, {}
  for i = 1, 4000 do
    local a, b = r:uniform() * 4 - 2, r:uniform() * 4 - 2
    X[i] = { a, b }
    y[i] = (r:uniform() < L.sigmoid(0.5 + 1.5 * a - 1.0 * b)) and 1 or 0
  end
  local m = L.fit(X, y, 0)
  assert(math.abs(m.bias - 0.5) < 0.15 and math.abs(m.weights[1] - 1.5) < 0.15 and math.abs(m.weights[2] + 1.0) < 0.15,
    string.format("%.3f %.3f %.3f", m.bias, m.weights[1], m.weights[2]))
end)

test("JSON round trip", function()
  local s = J.encode({ a = { 1, 2.5, "x\"y\n" }, b = true, c = J.object({}), d = {} })
  eq(s, '{"a":[1,2.5,"x\\"y\\n"],"b":true,"c":{},"d":[]}')
  local back = J.decode(s)
  eq(back.a[3], "x\"y\n"); eq(back.a[2], 2.5); eq(back.b, true)
  eq(J.decode('{"k": [ -1.5e2, null, false ]}').k[1], -150)
end)

test("a depth-4 search player beats a random player", function()
  local me = { kind = "search", depth = 4, eval = F.learned_eval(TEST_MODEL) }
  local rnd = { kind = "random" }
  for g = 1, 6 do
    local red, yellow, mine = me, rnd, 1
    if g % 2 == 0 then red, yellow, mine = rnd, me, 2 end
    eq((P.play_game(red, yellow, {}, Rng.new(g))), mine, "game " .. g)
  end
end)

test("the app answers JSON requests and reports bad ones", function()
  local init = J.decode(App.handle(J.encode({ op = "init", model = TEST_MODEL }))).ok
  eq(#init.levels, 5)
  local res = J.decode(App.handle('{"op":"move","moves":[4,4,3],"level":"medium","seed":3}')).ok
  assert(res.column >= 1 and res.column <= 7 and res.nodes > 0)
  eq(#res.position.moves, 4)
  local race = J.decode(App.handle('{"op":"race","moves":[4,4],"depth":4}')).ok
  assert(race.minimax.nodes > race.alphabeta.nodes and race.alphabeta.nodes >= race.ordered.nodes)
  eq(race.minimax.column, race.ordered.column)
  local bad = J.decode(App.handle('{"op":"move","moves":[1,1,1,1,1,1,1]}'))
  assert(bad.error and bad.error:find("not playable"))
  local won = J.decode(App.handle('{"op":"position","moves":[1,2,1,2,1,2,1]}')).ok
  eq(won.status, 1); eq(#won.line, 4); eq(won.red_chance, 1)
end)

-- The same numbers must come out of native Lua and Fengari: node counts and moves of a fixed set of searches.
test("search fingerprint (native Lua = Fengari)", function()
  local ev, fp = F.learned_eval(TEST_MODEL), 0
  for i, ms in ipairs({ {}, { 4, 4 }, { 3, 4, 3, 4 }, { 1, 2, 3, 4, 5 } }) do
    local c, _, _, n = S.best_move(Board.from_moves(ms), { depth = 5, eval = ev })
    fp = fp + i * (n * 8 + c)
  end
  eq(fp, 110138)
  print("     fingerprint " .. fp)
end)

-- The trained model, if train/train.lua has written it.
local f = io.open and io.open("build/model.json", "r")
if f then
  local model = J.decode(f:read("a")); f:close()
  test("the trained model loads and weights threats sensibly", function()
    eq(#model.weights, F.N)
    assert(model.weights[11] > 0 and model.weights[12] < 0, "a win in hand helps its owner")
    assert(model.weights[3] > 0 and model.weights[4] < 0, "open threes help their owner")
  end)
end

print(string.format("%d passed, %d failed (%s%s)", passed, failed, _VERSION, FENGARI and ", Fengari" or ""))
if failed > 0 then os.exit(1) end
return true
