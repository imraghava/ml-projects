// Runs a Lua file with Fengari (Lua 5.3 written in JavaScript), the same Lua the browser runs, so the tests prove the
// code works there and not only in native Lua.     node scripts/lua.mjs tests/run_tests.lua
import fengari from 'fengari';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const { lua, lauxlib, lualib, to_luastring } = fengari;
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const file = process.argv[2];
if (!file) { console.error('usage: node scripts/lua.mjs FILE.lua [args]'); process.exit(2); }

const L = lauxlib.luaL_newstate();
lualib.luaL_openlibs(L);
// arg table, like the lua command line, and package.path pointing at lib/
lua.lua_createtable(L, 0, 0);
process.argv.slice(3).forEach((a, i) => { lua.lua_pushstring(L, to_luastring(a)); lua.lua_rawseti(L, -2, i + 1); });
lua.lua_pushstring(L, to_luastring(file)); lua.lua_rawseti(L, -2, 0);
lua.lua_setglobal(L, to_luastring('arg'));
lua.lua_pushstring(L, to_luastring('FENGARI')); lua.lua_pushboolean(L, true); lua.lua_settable(L, lua.LUA_REGISTRYINDEX);
const setup = `package.path = ${JSON.stringify(path.join(root, 'lib') + '/?.lua;')} .. package.path; FENGARI = true`;
if (lauxlib.luaL_dostring(L, to_luastring(setup)) !== lua.LUA_OK) throw new Error('setup failed');
if (lauxlib.luaL_loadfile(L, to_luastring(file)) !== lua.LUA_OK || lua.lua_pcall(L, 0, 1, 0) !== lua.LUA_OK) {
  console.error(lua.lua_tojsstring(L, -1));
  process.exit(1);
}
const ret = lua.lua_toboolean(L, -1) || lua.lua_isnil(L, -1);
process.exit(ret ? 0 : 1);
