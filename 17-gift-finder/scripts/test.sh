#!/usr/bin/env bash
# Tests the plain-Dart core (no packages, so it works without pub.dev): 11 tests.
#   scripts/test.sh           # run the tests
#   scripts/test.sh --train   # re-train first (rewrites reports/ and core/lib/src/trained.dart)
set -euo pipefail
cd "$(dirname "$0")/../core"
if [ "${1:-}" = "--train" ]; then dart run bin/train.dart; fi
dart analyze --fatal-infos lib bin test
dart run test/run_tests.dart
