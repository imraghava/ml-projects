#!/usr/bin/env bash
# Runs the R tests (16 tests) with native R if it's installed, otherwise with webR in Node (npm ci first).
#   scripts/test.sh           # run the tests
#   scripts/test.sh --train   # re-train first (rewrites reports/ and R/trained.R)
set -euo pipefail
cd "$(dirname "$0")/.."
if command -v Rscript >/dev/null 2>&1; then run() { Rscript "$@"; }; else run() { node scripts/rscript.mjs "$@"; }; fi
if [ "${1:-}" = "--train" ]; then run train/train.R; fi
run tests/run_tests.R
