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
