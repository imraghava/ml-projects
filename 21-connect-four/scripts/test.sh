#!/usr/bin/env bash
# Runs the tests in native Lua and in Fengari (the Lua the browser runs). With --train, trains first.
set -euo pipefail
cd "$(dirname "$0")/.."
LUA=${LUA:-lua}
if [ "${1:-}" = "--train" ]; then $LUA train/train.lua; fi
$LUA tests/run_tests.lua
node scripts/lua.mjs tests/run_tests.lua
