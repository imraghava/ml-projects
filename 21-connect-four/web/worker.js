// Runs the Lua code in a Web Worker with Fengari (Lua 5.3 written in JavaScript), so the page stays smooth while the
// AI searches. The page sends JSON requests; Lua answers with JSON; this file only passes them along.
self.window = self; // fengari-web's bundle attaches itself to `window`, which a worker calls `self`
importScripts('fengari-web.js');
const { lua, lauxlib, lualib, to_luastring } = self.fengari;
let L = null;

async function boot() {
  const t0 = performance.now();
  const [src, model] = await Promise.all([
    fetch('connect4.lua').then((r) => r.text()),
    fetch('model.json').then((r) => r.json()),
  ]);
  L = lauxlib.luaL_newstate();
  lualib.luaL_openlibs(L);
  if (lauxlib.luaL_loadbuffer(L, to_luastring(src), null, to_luastring('=connect4')) !== lua.LUA_OK
      || lua.lua_pcall(L, 0, 1, 0) !== lua.LUA_OK) {
    throw new Error(lua.lua_tojsstring(L, -1));
  }
  lua.lua_setglobal(L, to_luastring('APP'));
  const info = call({ op: 'init', model });
  return { ...info, ms: Math.round(performance.now() - t0) };
}

function call(req) {
  lua.lua_getglobal(L, to_luastring('APP'));
  lua.lua_getfield(L, -1, to_luastring('handle'));
  lua.lua_pushstring(L, to_luastring(JSON.stringify(req)));
  const t0 = performance.now();
  if (lua.lua_pcall(L, 1, 1, 0) !== lua.LUA_OK) {
    const msg = lua.lua_tojsstring(L, -1);
    lua.lua_settop(L, 0);
    throw new Error(msg);
  }
  const out = JSON.parse(lua.lua_tojsstring(L, -1));
  lua.lua_settop(L, 0);
  if (out.error) throw new Error(out.error);
  out.ok.ms = Math.round(performance.now() - t0);
  return out.ok;
}

let queue = Promise.resolve();
self.onmessage = (e) => {
  const { id, type, req } = e.data;
  queue = queue.then(async () => {
    try {
      const result = type === 'boot' ? await boot() : call(req);
      self.postMessage({ id, result });
    } catch (err) {
      self.postMessage({ id, error: String(err && err.message ? err.message : err) });
    }
  });
};
