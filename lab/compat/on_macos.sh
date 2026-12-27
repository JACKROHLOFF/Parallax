#!/bin/bash
# on_macos.sh OUT: what the GitHub Mac does for us. RUN_MACOS names the batches, one per line with their arguments; lines with # are notes.
# Results go to OUT (kept a day as an artifact, and packed into the log). Bash 3.2.
set -uo pipefail
cd "$(dirname "$0")"; here=$PWD; out=$1; mkdir -p "$out"
sw_vers | tee "$out/system.txt"; xcrun clang --version | head -1 | tee -a "$out/system.txt"; sysctl -n machdep.cpu.brand_string hw.ncpu hw.memsize | tee -a "$out/system.txt"
defaults write com.apple.CrashReporter DialogType none
arch -x86_64 /usr/bin/true 2>/dev/null && echo "Intel programs run (Rosetta)" | tee -a "$out/system.txt"
while read -r batch args; do
  case $batch in ''|'#'*) continue ;; esac
  begin=$SECONDS; echo "== $batch $args"
  case $batch in
    stock) # NAME ONLY-pattern ARCH...
      set -- $args; name=$1 only=$2; shift 2
      [[ -d $RUNNER_TEMP/tests ]] || ./get_tests.sh "$RUNNER_TEMP/tests" | tee "$out/tests.txt"
      ONLY=$only python3 -I stock.py "$RUNNER_TEMP/tests" "$out/$name.tsv" "$@" ;;
    asked) # NAME...: the questions of asked/NAME.m; the answers go to OUT/NAME.macos and into the log
      for name in $args; do
        xcrun clang -w -framework AppKit "asked/$name.m" -o "$RUNNER_TEMP/$name" || continue
        ("$RUNNER_TEMP/$name" > "$out/$name.macos" 2> "$out/$name.said" & at=$!; (sleep 180; kill $at 2>/dev/null) & wait $at; echo "$name ended with $?")
        echo "==== $name"; cat "$out/$name.macos"; echo "==== end of $name"
      done ;;
    looks) # what SwiftUI draws, piece by piece (looks/looks.swift): OUT/looks/PAGE-PIECE.png and sizes.tsv
      xcrun swiftc -parse-as-library -swift-version 5 looks/looks.swift -o "$RUNNER_TEMP/looks" 2> "$out/looks.said" || { tail -20 "$out/looks.said"; continue; }
      ("$RUNNER_TEMP/looks" save "$out/looks" > "$out/looks.log" 2>&1 & at=$!; (sleep 240; kill $at 2>/dev/null) & wait $at; echo "looks ended with $?")
      ls "$out/looks" | wc -l; echo "==== looks"; cat "$out/looks/sizes.tsv"; echo "==== end of looks" ;;
    survey) # FRAMEWORK...
      python3 -m venv "$RUNNER_TEMP/venv" && "$RUNNER_TEMP/venv/bin/pip" -q install clang==21.1.7 && "$RUNNER_TEMP/venv/bin/python" survey.py "$out/survey.tsv" $args ;;
    *) echo "no such batch: $batch" ;;
  esac || echo "$batch ended with an error"
  echo "== $batch took $((SECONDS - begin)) s"
done < RUN_MACOS
