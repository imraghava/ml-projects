#!/usr/bin/env bash
# Compiles the C++ to WebAssembly with Emscripten: build/route.js + build/route.wasm for the page, and
# build/tests.js (the same tests, run under Node against the real files).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
FLAGS=(-O2 -std=c++17 -sALLOW_MEMORY_GROWTH=1)
em++ "${FLAGS[@]}" wasm/api.cpp -o build/route.js \
  -sMODULARIZE=1 -sEXPORT_ES6=1 -sEXPORT_NAME=createRoute -sENVIRONMENT=web \
  -sEXPORTED_FUNCTIONS=_rp_alloc,_rp_load,_rp_set_model,_rp_prepare_landmarks,_rp_nearest,_rp_fingerprint,_rp_route,_rp_estimates,_malloc,_free \
  -sEXPORTED_RUNTIME_METHODS=UTF8ToString,HEAPU8
em++ "${FLAGS[@]}" tests/tests.cpp wasm/api.cpp -o build/tests.js -sNODERAWFS=1 -sENVIRONMENT=node -sEXIT_RUNTIME=1
ls -l build/route.js build/route.wasm build/tests.js
