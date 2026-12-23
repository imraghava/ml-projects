#!/usr/bin/env bash
# Builds and tests the C# coach with no internet needed (no NuGet packages): the core, the trainer and the tests.
#   scripts/test.sh           # run the 11 tests
#   scripts/test.sh --train   # re-train first (rewrites reports/ and src/Coach.Core/Resources/model.txt)
set -euo pipefail
cd "$(dirname "$0")/.."
cfg=()
if [ "${OFFLINE:-1}" = "1" ]; then mkdir -p scripts/empty-feed; cfg=(--configfile scripts/offline.nuget.config); fi
dotnet restore src/Coach.Trainer "${cfg[@]}" > /dev/null
dotnet restore tests/Coach.Tests "${cfg[@]}" > /dev/null
if [ "${1:-}" = "--train" ]; then dotnet run --no-restore -c Release --project src/Coach.Trainer; fi
dotnet run --no-restore -c Release --project tests/Coach.Tests
