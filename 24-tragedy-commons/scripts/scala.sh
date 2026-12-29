#!/usr/bin/env bash
# Compiles and runs the Scala code on the JVM with nothing but Java 17+ and the official Scala 3 release
# (downloaded once from GitHub into build/, no sbt or Maven needed).
#
#   scripts/scala.sh compile                 # core + train + tests -> build/classes
#   scripts/scala.sh run <MainObject> [args] # e.g. scripts/scala.sh run Tests
set -euo pipefail
cd "$(dirname "$0")/.."
VER="${SCALA_VERSION:-3.7.4}"
HOME_DIR="${SCALA3_HOME:-build/scala3-$VER}"
if [ ! -d "$HOME_DIR/maven2" ]; then
  mkdir -p build
  echo "Downloading Scala $VER from GitHub releases..." >&2
  curl -fsSL "https://github.com/scala/scala3/releases/download/$VER/scala3-$VER.tar.gz" | tar xz -C build
  HOME_DIR="build/scala3-$VER"
fi
jars() { find "$HOME_DIR/maven2" -name '*.jar' ! -name '*sources*' | grep -E "$1" | tr '\n' ':'; }
COMPILER_CP="$(jars 'scala3-compiler_3|scala3-library_3|scala-library|tasty-core|scala3-interfaces|compiler-interface|util-interface|scala-asm')"
LIB_CP="$(jars "scala3-library_3-$VER.jar|scala-library-2")"
OUT=build/classes

case "${1:-compile}" in
  compile)
    rm -rf "$OUT" && mkdir -p "$OUT"
    java -cp "$COMPILER_CP" dotty.tools.dotc.Main -usejavacp -deprecation -feature -Werror -d "$OUT" \
      core/commons/*.scala train/*.scala tests/*.scala 2>&1 | grep -v '^Picked up' || true
    [ -f "$OUT/Tests.class" ] || { echo "compile failed" >&2; exit 1; }
    ;;
  run)
    shift
    main="$1"; shift
    java -Xss8m -cp "$LIB_CP:$OUT" "$main" "$@" 2> >(grep -v '^Picked up' >&2)
    ;;
  *) echo "usage: $0 compile | run <Main> [args]" >&2; exit 2 ;;
esac
