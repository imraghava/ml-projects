#!/usr/bin/env bash
# Compares four recipes for the self-play training games. Each recipe trains a model and plays it against the
# hand-written evaluation on 50 TUNING openings (seeds 250001+, never the test openings) at depths 1-4.
# The best recipe is the default in train.lua.   Writes reports/DATA_TUNING.md.   Run from the project folder.
set -euo pipefail
LUA=${LUA:-lua}
tmp=$(mktemp -d)
recipes=("3 0.15 0" "3 0.05 8" "4 0.05 8" "2 0.1 8")
for r in "${recipes[@]}"; do
  set -- $r
  C4_TUNE=1 C4_DEPTH=$1 C4_RANDOM=$2 C4_OPEN=$3 $LUA train/train.lua "$tmp/r" "$tmp/m.json" 2> "$tmp/$1_$2_$3.log" &
done
wait
{
  echo "# Choosing how to generate the training games (written by train/tune_data.sh)"
  echo
  echo "Learned evaluation vs the hand-written one on 50 tuning openings x 2 colours (not the test openings)."
  echo
  echo "| Search depth of the data players | Random moves | Random opening moves | Score at depth 1 | 2 | 3 | 4 | Mean |"
  echo "|---|---|---|---|---|---|---|---|"
  for r in "${recipes[@]}"; do
    set -- $r
    f="$tmp/$1_$2_$3.log"
    s=$(grep -o 'learned scores [0-9.]*%' "$f" | grep -o '[0-9.]*%' | tr '\n' '|' | sed 's/|/ | /g')
    m=$(grep -o 'depths 1-4: [0-9.]*%' "$f" | grep -o '[0-9.]*%')
    echo "| $1 | $(awk "BEGIN{print $2*100}")% | $( [ "$3" = 0 ] && echo none || echo "0 to $3") | $s$m |"
  done
} > reports/DATA_TUNING.md
cat reports/DATA_TUNING.md
