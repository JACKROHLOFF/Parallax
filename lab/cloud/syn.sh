#!/bin/bash
# syn.sh FILE...: check sources with the build's own flags for Intel, without building (new files borrow the flags of a neighbour: FILE=NEIGHBOUR)
cd "${LAB:-/srv/lab}"/devbuild
for a; do f=${a%%=*} n=${a#*=}
  [[ -e $LAB/scratch/commands.txt && $LAB/scratch/commands.txt -nt build.ninja ]] || $LAB/tools/bin/ninja -t commands > $LAB/scratch/commands.txt 2>/dev/null || $(ls -d /nix/store/*ninja-1*/bin/ninja | head -1) -t commands > $LAB/scratch/commands.txt
  c=$(grep -m1 -F -- " -c $LAB/src/darling-work/$n" $LAB/scratch/commands.txt)
  [[ -n $c ]] || { echo "no command for $n"; continue; }
  c=${c//"$LAB/src/darling-work/$n"/"$LAB/src/darling-work/$f"}; c=${c/ -arch arm64/}
  c=$(sed -E 's# -o [^ ]+\.o # -fsyntax-only #; s# -MD -MT [^ ]+ -MF [^ ]+##' <<< "$c")
  echo "== $f"; eval "$c" 2>&1 | grep -E "error|warning: (incompatible|instance method|class method|.*undeclared|unused|method definition|call to undeclared|implicit)" | head -12
done
