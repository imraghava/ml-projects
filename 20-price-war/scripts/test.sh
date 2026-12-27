#!/usr/bin/env bash
# Runs the PHP tests in native PHP (if installed) and in php-wasm under Node (npm ci first).
#   scripts/test.sh           # run the tests
#   scripts/test.sh --train   # re-train first (rewrites reports/ and build/agents.json; about 1-4 minutes)
set -euo pipefail
cd "$(dirname "$0")/.."
JIT=(-d opcache.enable_cli=1 -d opcache.jit=tracing -d opcache.jit_buffer_size=64M)
if [ "${1:-}" = "--train" ]; then php "${JIT[@]}" train/train.php; fi
if command -v php >/dev/null 2>&1; then echo "== native PHP"; php tests/run_tests.php; fi
if [ -d node_modules/@php-wasm ]; then echo "== php-wasm (what the browser runs)"; node scripts/php.mjs tests/run_tests.php; fi
