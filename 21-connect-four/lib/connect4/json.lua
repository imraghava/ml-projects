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
