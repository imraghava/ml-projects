#!/usr/bin/env bash
# Runs the Ruby tests in native Ruby (if installed) and in ruby.wasm under Node (npm ci first).
#   scripts/test.sh           # run the tests
#   scripts/test.sh --train   # get the books and re-train first (rewrites reports/ and build/models.bin; about 3 minutes)
set -euo pipefail
cd "$(dirname "$0")/.."
if [ "${1:-}" = "--train" ]; then scripts/get_data.sh && ruby train/train.rb; fi
if command -v ruby >/dev/null 2>&1; then echo "== native Ruby"; ruby tests/run_tests.rb; fi
if [ -d node_modules/@ruby ]; then echo "== ruby.wasm (what the browser runs)"; node scripts/ruby.mjs tests/run_tests.rb; fi
