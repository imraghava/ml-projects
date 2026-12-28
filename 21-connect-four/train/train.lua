-- Trains the learned evaluation and measures everything the README reports.
--
--     lua train/train.lua [reports_dir] [model.json]      (defaults: reports/ and build/model.json)
--
-- 1. Training data: 3,000 self-play games between two noisy search players (hand-written evaluation, 3 moves ahead,
--    15% random moves), seeds 1-3000. Every position is labelled with how that game ended for red (1 win, 0.5 draw,
--    0 loss). Games 1-2400 train, 2401-3000 validate (to pick the L2 penalty); the model is then refit on all 3,000.
-- 2. Held-out games: 1,000 more games from seeds 100001-101000, never used for any choice: log loss and accuracy of
--    the learned model against the hand-written score (turned into a probability by a 1-D logistic fit on training
--    games) and against always predicting the average.
-- 3. Held-out openings: 100 random 4-move openings (seeds 200001+). At each depth, the learned evaluation plays the
--    hand-written one from every opening twice, once with each colour. Same search, same depth: only the evaluation
--    differs.
-- 4. Pruning: positions visited by plain minimax vs alpha-beta (left to right) vs alpha-beta (centre first).
-- 5. Each difficulty level against a random player.
package.path = "lib/?.lua;" .. package.path
local Board = require("connect4.board")
local F = require("connect4.features")
local S = require("connect4.search")
local P = require("connect4.players")
local Rng = require("connect4.rng")
local L = require("connect4.logreg")
local J = require("connect4.json")

local REPORTS = arg[1] or "reports"
local MODEL_OUT = arg[2] or "build/model.json"
local CFG = {
  data_depth = tonumber(os.getenv("C4_DEPTH") or "3"), data_random = tonumber(os.getenv("C4_RANDOM") or "0.15"),
  data_opening_max = tonumber(os.getenv("C4_OPEN") or "0"), tune_seed = 250000, train_games = 2400, val_games = 600, test_games = 1000,
  test_seed = 100000, opening_seed = 200000, openings = 100, opening_moves = 4,
  lambdas = { 0.01, 0.1, 1, 10, 100, 1000 }, duel_depths = { 1, 2, 3, 4, 5, 6 },
  prune_positions = 20, prune_depths_minimax = 6, prune_depths = 8, vs_random_games = 50,
}
local T0 = os.clock()
local function log(...) io.stderr:write(string.format("[%6.1fs] ", os.clock() - T0), string.format(...), "\n") end
local function r4(v) return math.floor(v * 10000 + 0.5) / 10000 end
local function r1(v) return math.floor(v * 10 + 0.5) / 10 end

local hand_player = { kind = "search", depth = CFG.data_depth, eval = F.hand_eval, random = CFG.data_random }

local function games(from, to)
  local X, y, results = {}, {}, { 0, 0, 0 }
  for g = from, to do
    local rng = Rng.new(g)
    local opening, b = {}, Board.new()
    if CFG.data_opening_max > 0 then
      for _ = 1, rng:int(CFG.data_opening_max + 1) - 1 do
        local legal = P.legal(b)
        local c = legal[rng:int(#legal)]
        if b:is_winning_move(c) then break end
        b:play(c); opening[#opening + 1] = c
      end
    end
    local winner, _, pos = P.play_game(hand_player, hand_player, opening, rng, true)
    local label = (winner == 1) and 1 or ((winner == 2) and 0 or 0.5)
    results[winner + 1] = results[winner + 1] + 1
    for _, x in ipairs(pos) do X[#X + 1] = x; y[#y + 1] = label end
  end
  return X, y, { draws = results[1], red = results[2], yellow = results[3] }
end

-- 1. Data and training --------------------------------------------------------------------------------------------
local Xtr, ytr, rtr = games(1, CFG.train_games)
local Xva, yva = games(CFG.train_games + 1, CFG.train_games + CFG.val_games)
log("training data: %d positions from %d games (red won %d, yellow %d, draws %d); validation %d positions",
  #Xtr, CFG.train_games, rtr.red, rtr.yellow, rtr.draws, #Xva)

local tuning, best_lambda, best_loss = {}, nil, math.huge
for _, lam in ipairs(CFG.lambdas) do
  local m = L.fit(Xtr, ytr, lam)
  local probs = {}
  for i, x in ipairs(Xva) do probs[i] = L.predict(m, x) end
  local loss = L.log_loss(probs, yva)
  tuning[#tuning + 1] = { lambda = lam, val_log_loss = r4(loss) }
  log("lambda %g: validation log loss %.4f bits", lam, loss)
  if loss < best_loss - 1e-9 then best_loss, best_lambda = loss, lam end
end

local Xall, yall = {}, {}
for i, x in ipairs(Xtr) do Xall[i] = x; yall[i] = ytr[i] end
for i, x in ipairs(Xva) do Xall[#Xall + 1] = x; yall[#yall + 1] = yva[i] end
local fitted = L.fit(Xall, yall, best_lambda)
-- Rounded to 6 decimals, so play does not depend on the last bits of exp() on a given machine.
local model = { bias = math.floor(fitted.bias * 1e6 + 0.5) / 1e6, weights = {} }
for j = 1, F.N do model.weights[j] = math.floor(fitted.weights[j] * 1e6 + 0.5) / 1e6 end
log("chosen lambda %g; refit on %d positions", best_lambda, #Xall)

-- Hand score as a probability: 1-D logistic regression on red's hand score minus yellow's... fitted on training only.
local function hand_feature(x) return { F.hand_score(x, 1) - F.hand_score(x, 2), x[13] } end
local Htr = {}
for i, x in ipairs(Xall) do Htr[i] = hand_feature(x) end
local hand_cal = L.fit(Htr, yall, 0)
local mean_label = 0
for _, v in ipairs(yall) do mean_label = mean_label + v end
mean_label = mean_label / #yall

-- 2. Held-out games -------------------------------------------------------------------------------------------------
local Xte, yte, rte = games(CFG.test_seed + 1, CFG.test_seed + CFG.test_games)
local pl, ph, pc = {}, {}, {}
for i, x in ipairs(Xte) do
  pl[i] = L.predict(model, x); ph[i] = L.predict(hand_cal, hand_feature(x)); pc[i] = mean_label
end
local function accuracy(probs)
  local right, n = 0, 0
  for i, v in ipairs(yte) do
    if v ~= 0.5 then
      n = n + 1
      if (probs[i] > 0.5) == (v == 1) then right = right + 1 end
    end
  end
  return 100 * right / n, n
end
local acc_l, decisive = accuracy(pl)
local acc_h = accuracy(ph)
local acc_c = accuracy(pc)
local prediction = {
  positions = #Xte, decisive_positions = decisive, games = CFG.test_games,
  results = rte,
  learned = { log_loss = r4(L.log_loss(pl, yte)), accuracy = r1(acc_l) },
  hand = { log_loss = r4(L.log_loss(ph, yte)), accuracy = r1(acc_h) },
  constant = { log_loss = r4(L.log_loss(pc, yte)), accuracy = r1(acc_c) },
}
log("held-out games: log loss learned %.4f, hand %.4f, constant %.4f; accuracy %.1f%% vs %.1f%% vs %.1f%%",
  prediction.learned.log_loss, prediction.hand.log_loss, prediction.constant.log_loss, acc_l, acc_h, acc_c)

-- 3. Duels on held-out openings --------------------------------------------------------------------------------------
local function make_openings(seed, count)
  local openings, seen, s = {}, {}, seed
  while #openings < count do
    s = s + 1
    local rng, b = Rng.new(s), Board.new()
    for _ = 1, CFG.opening_moves do
      local legal = P.legal(b)
      b:play(legal[rng:int(#legal)])
    end
    local key = table.concat(b.history, "")
    if not seen[key] then seen[key] = true; openings[#openings + 1] = { table.unpack(b.history) } end
  end
  return openings
end

local learned_eval = F.learned_eval(model)
local function duel(openings, depths)
  local out = {}
  for _, d in ipairs(depths) do
  local A = { kind = "search", depth = d, eval = learned_eval }
  local B = { kind = "search", depth = d, eval = F.hand_eval }
  local w, dr, l, plies = 0, 0, 0, 0
  for _, op in ipairs(openings) do
    for colour = 1, 2 do
      local red, yellow = A, B
      if colour == 2 then red, yellow = B, A end
      local winner, hist = P.play_game(red, yellow, op, Rng.new(1))
      plies = plies + #hist
      if winner == 0 then dr = dr + 1 elseif winner == colour then w = w + 1 else l = l + 1 end
    end
  end
  local n = w + dr + l
  out[#out + 1] = { depth = d, games = n, learned_wins = w, draws = dr, hand_wins = l,
    learned_score = r1(100 * (w + 0.5 * dr) / n), mean_moves = r1(plies / n) }
  log("depth %d: learned %d wins, %d draws, hand %d wins (learned scores %.1f%%)", d, w, dr, l, 100 * (w + 0.5 * dr) / n)
  end
  return out
end
if os.getenv("C4_TUNE") then
  local tot = 0
  for _, r in ipairs(duel(make_openings(CFG.tune_seed, 50), { 1, 2, 3, 4 })) do tot = tot + r.learned_score end
  log("TUNING mean learned score at depths 1-4: %.1f%%", tot / 4)
  os.exit(0)
end
local openings = make_openings(CFG.opening_seed, CFG.openings)
local duels = duel(openings, CFG.duel_depths)

-- 4. Pruning ----------------------------------------------------------------------------------------------------------
local pruning = {}
for d = 1, CFG.prune_depths do
  local sums = { minimax = 0, ab_left = 0, ab_centre = 0 }
  for i = 1, CFG.prune_positions do
    local b = Board.from_moves(openings[i])
    if d <= CFG.prune_depths_minimax then
      local _, _, _, n = S.best_move(b, { depth = d, eval = learned_eval, prune = false })
      sums.minimax = sums.minimax + n
    end
    local _, _, _, n1 = S.best_move(b, { depth = d, eval = learned_eval, order = S.LEFT_TO_RIGHT })
    local _, _, _, n2 = S.best_move(b, { depth = d, eval = learned_eval })
    sums.ab_left, sums.ab_centre = sums.ab_left + n1, sums.ab_centre + n2
  end
  local k = CFG.prune_positions
  pruning[#pruning + 1] = {
    depth = d,
    minimax = (d <= CFG.prune_depths_minimax) and math.floor(sums.minimax / k + 0.5) or nil,
    alphabeta_left_to_right = math.floor(sums.ab_left / k + 0.5),
    alphabeta_centre_first = math.floor(sums.ab_centre / k + 0.5),
  }
  log("depth %d nodes: minimax %s, alpha-beta %d, alpha-beta centre-first %d", d,
    tostring(pruning[d].minimax), pruning[d].alphabeta_left_to_right, pruning[d].alphabeta_centre_first)
end

-- 5. Levels against a random player ----------------------------------------------------------------------------------
local vs_random = {}
for _, lv in ipairs(P.LEVELS) do
  if lv.depth <= 6 then
    local me = { kind = "search", depth = lv.depth, eval = learned_eval, random = lv.random }
    local rnd = { kind = "random" }
    local w, n = 0, 0
    for g = 1, CFG.vs_random_games do
      for colour = 1, 2 do
        local rng = Rng.new(300000 + g * 2 + colour)
        local red, yellow = me, rnd
        if colour == 2 then red, yellow = rnd, me end
        local winner = P.play_game(red, yellow, {}, rng)
        n = n + 1
        if winner == colour then w = w + 1 end
      end
    end
    vs_random[#vs_random + 1] = { level = lv.name, depth = lv.depth, random = lv.random, games = n, win_rate = r1(100 * w / n) }
    log("%s vs random: %.1f%% wins", lv.name, 100 * w / n)
  end
end

-- Write everything ---------------------------------------------------------------------------------------------------
local named = {}
for j = 1, F.N do named[j] = { feature = F.NAMES[j], weight = model.weights[j] } end
local results = {
  config = CFG, training = { positions = #Xall, games = CFG.train_games + CFG.val_games, results = rtr, lambda = best_lambda, tuning = tuning },
  model = { bias = model.bias, weights = named },
  prediction = prediction, duels = duels, pruning = pruning, vs_random = vs_random,
  seconds = math.floor(os.clock() - T0 + 0.5),
}
CFG.lambdas = nil -- written once, above, via tuning
local function write(path, text)
  local f = assert(io.open(path, "w"))
  f:write(text)
  f:close()
end
os.execute("mkdir -p " .. REPORTS .. " $(dirname " .. MODEL_OUT .. ")")
write(REPORTS .. "/results.json", J.encode(results) .. "\n")
write(MODEL_OUT, J.encode({ bias = model.bias, weights = model.weights, names = F.NAMES }) .. "\n")

local md = {}
local function add(s) md[#md + 1] = s end
add("# Results (written by train/train.lua)\n")
add(string.format("Training: %d positions from %d self-play games (depth-%d hand-written search, %d%% random moves). L2 penalty %g chosen on validation games.\n",
  #Xall, CFG.train_games + CFG.val_games, CFG.data_depth, math.floor(CFG.data_random * 100 + 0.5), best_lambda))
add("| L2 penalty | Validation log loss (bits) |\n|---|---|")
for _, t in ipairs(tuning) do add(string.format("| %g | %.4f |", t.lambda, t.val_log_loss)) end
add("\n## Learned weights (logit of \"red wins\")\n\n| Feature | Weight |\n|---|---|")
add(string.format("| bias | %.4f |", model.bias))
for j = 1, F.N do add(string.format("| %s | %.4f |", F.NAMES[j], model.weights[j])) end
add(string.format("\n## Who wins from here? %d positions from %d held-out games\n", #Xte, CFG.test_games))
add("| Predictor | Log loss (bits, lower is better) | Accuracy on decisive games |\n|---|---|---|")
add(string.format("| Always the average | %.4f | %.1f%% |", prediction.constant.log_loss, prediction.constant.accuracy))
add(string.format("| Hand-written score, calibrated | %.4f | %.1f%% |", prediction.hand.log_loss, prediction.hand.accuracy))
add(string.format("| **Learned model** | **%.4f** | **%.1f%%** |", prediction.learned.log_loss, prediction.learned.accuracy))
add(string.format("\n## Learned vs hand-written evaluation, same search depth, %d held-out openings x 2 colours\n", CFG.openings))
add("| Depth | Learned wins | Draws | Hand-written wins | Learned score |\n|---|---|---|---|---|")
for _, d in ipairs(duels) do add(string.format("| %d | %d | %d | %d | %.1f%% |", d.depth, d.learned_wins, d.draws, d.hand_wins, d.learned_score)) end
add(string.format("\n## Positions searched (mean over %d positions)\n", CFG.prune_positions))
add("| Depth | Minimax | Alpha-beta, left to right | Alpha-beta, centre first |\n|---|---|---|---|")
for _, p in ipairs(pruning) do
  add(string.format("| %d | %s | %d | %d |", p.depth, p.minimax and tostring(p.minimax) or "-", p.alphabeta_left_to_right, p.alphabeta_centre_first))
end
add("\n## Difficulty levels against a random player\n\n| Level | Depth | Random moves | Win rate |\n|---|---|---|---|")
for _, v in ipairs(vs_random) do add(string.format("| %s | %d | %d%% | %.1f%% |", v.level, v.depth, math.floor(v.random * 100 + 0.5), v.win_rate)) end
write(REPORTS .. "/RESULTS.md", table.concat(md, "\n") .. "\n")
log("wrote %s/results.json, %s/RESULTS.md and %s", REPORTS, REPORTS, MODEL_OUT)
