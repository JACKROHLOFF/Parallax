#!/bin/bash
# many.sh TIMES FILE VERSION...: one test many times on each version, to find what only fails now and then. Prints how often it passed and what the failures said.
# BUSY=5: that many programs keep the computer busy meanwhile. Answers of the window system and of other threads then arrive together or late, as on a computer that works: a fault that a quiet
# computer showed in none of 45 rounds came in 11 of 14 (a hidden window that had asked for the keyboard took it when it was shown).
# The links to the test and what it said stay in scratch/many-TEST; the next call uses them again.
source "${LAB:-/srv/lab}/cloud-env.sh"
cd "$LAB" || exit 1
times=$1 file=$(readlink -f "$2")
shift 2
stem=$(basename "${file%.*}") kind=${file##*.}
folder=$LAB/scratch/many-$stem
mkdir -p "$folder"
tests=()
for ((i = 1; i <= times; i++)); do
  ln -sfn "$file" "$folder/$stem-$i.$kind"
  tests+=("$folder/$stem-$i.$kind")
done
busy=()
trap '[[ ${#busy[@]} -eq 0 ]] || kill "${busy[@]}" 2>/dev/null' EXIT
for ((i = 0; i < ${BUSY:-0}; i++)); do
  timeout 1800 yes > /dev/null &
  busy+=($!)
done
for v; do
  MACLAB_PARTS=$LAB/exp/parts/$v ARCHS=x86_64 FULL=1 LIMIT=${LIMIT:-500} LINES_SHOWN=100000 bash t.sh "${tests[@]}" > "$folder/said-$v" 2>&1
  echo "$v: $(grep -c '^ok ' "$folder/said-$v") of $times passed"
  grep -A6 '^FAIL' "$folder/said-$v" | grep -v '^ok ' | cut -c1-240 | head -"${SHOW:-16}"
done
