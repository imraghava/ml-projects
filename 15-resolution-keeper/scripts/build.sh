#!/usr/bin/env bash
# Builds and tests everything with the plain Kotlin compiler (no Gradle needed):
#   1. compiles the shared Kotlin code for the JVM and runs the tests
#   2. (optional, with --train) re-trains the models and rewrites reports/ and TrainedModel.kt
#   3. compiles the same Kotlin code to JavaScript for the browser (Kotlin/JS IR)
#   4. assembles the static site in dist/
# KOTLIN_HOME should point at an unpacked kotlin-compiler zip; if it doesn't, the script downloads one.
set -euo pipefail
cd "$(dirname "$0")/.."
KOTLIN_VERSION=2.3.0
if [ -z "${KOTLIN_HOME:-}" ] || [ ! -x "$KOTLIN_HOME/bin/kotlinc" ]; then
  KOTLIN_HOME="$PWD/build/kotlinc"
  if [ ! -x "$KOTLIN_HOME/bin/kotlinc" ]; then
    mkdir -p build
    curl -sSL -o build/kotlin.zip "https://github.com/JetBrains/kotlin/releases/download/v$KOTLIN_VERSION/kotlin-compiler-$KOTLIN_VERSION.zip"
    (cd build && unzip -q kotlin.zip && rm kotlin.zip)
  fi
fi
K="$KOTLIN_HOME/bin"
LIB="$KOTLIN_HOME/lib"
mkdir -p build

echo "== JVM: compile and test"
"$K/kotlinc" -nowarn src/common/*.kt src/jvm/*.kt tests/*.kt -cp "$LIB/kotlin-test.jar" -d build/resolution.jar
CP="build/resolution.jar:$LIB/kotlin-stdlib.jar:$LIB/kotlin-test.jar"
if [ "${1:-}" = "--train" ]; then
  echo "== Train"
  java -cp "$CP" io.github.imraghava.resolution.TrainKt .
  "$K/kotlinc" -nowarn src/common/*.kt src/jvm/*.kt tests/*.kt -cp "$LIB/kotlin-test.jar" -d build/resolution.jar
fi
java -cp "$CP" io.github.imraghava.resolution.TestsKt

echo "== Kotlin/JS: compile for the browser"
rm -rf build/klib build/js
"$K/kotlinc-js" -nowarn -Xir-produce-klib-dir -libraries "$LIB/kotlin-stdlib-js.klib" \
  -ir-output-dir build/klib -ir-output-name resolution src/common/*.kt src/js/*.kt
"$K/kotlinc-js" -nowarn -Xir-produce-js -libraries "$LIB/kotlin-stdlib-js.klib" -Xinclude="$PWD/build/klib" \
  -ir-output-dir build/js -ir-output-name resolution -Xir-dce -module-kind plain
node scripts/smoke.mjs build/js/resolution.js

echo "== Site"
python3 scripts/build_site.py
