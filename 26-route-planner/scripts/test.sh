#!/usr/bin/env bash
# Compiles the C++ natively and runs the tests. With --train it first re-trains and re-measures everything
# (about 20 seconds) and rewrites reports/.
set -euo pipefail
cd "$(dirname "$0")/.."
CXX=${CXX:-g++}
mkdir -p build
$CXX -O2 -std=c++17 -Wall -Wextra -o build/train train/train.cpp
$CXX -O2 -std=c++17 -Wall -Wextra -o build/tests tests/tests.cpp wasm/api.cpp
if [ "${1:-}" = "--train" ]; then
  build/train data/graph.bin reports > /dev/null
  echo "re-trained: reports/results.json, reports/RESULTS.md"
fi
build/tests data/graph.bin reports/results.json
