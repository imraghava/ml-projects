#!/usr/bin/env bash
# Compiles the Scala code, optionally re-trains everything (about 10 seconds), and runs the 15 tests on the JVM.
#   scripts/test.sh            # tests only
#   scripts/test.sh --train    # train + measure (writes reports/), then the tests
# CI also runs the same tests in Scala.js on Node (see .github/workflows/tragedy-commons.yml).
set -euo pipefail
cd "$(dirname "$0")/.."
scripts/scala.sh compile
if [ "${1:-}" = "--train" ]; then
  scripts/scala.sh run Train reports
fi
scripts/scala.sh run Tests
