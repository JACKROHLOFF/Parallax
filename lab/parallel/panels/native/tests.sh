#!/bin/bash
# native/tests.sh OUT: builds the guest tests of tests/ against what run.sh built in OUT and runs them in the stand-in. The substitutions test needs a real NSTextView of Darling's and is left out; its walks are in replay.py.
set -uo pipefail
out=$(cd "$1" && pwd -P); here=$(cd "$(dirname "$0")" && pwd -P); set +u; . /usr/share/GNUstep/Makefiles/GNUstep.sh; set -u; gcc=$(dirname "$(gcc -print-libgcc-file-name)"); ak=$(cat "$out/appkit"); bad=0
flags=($(gnustep-config --objc-flags | sed 's/-MMD -MP//; s/-Wall//') -fobjc-runtime=gcc -I"$out/include" -I"$gcc/include" -I"$ak" -I"$ak/NSSystemInfoPanel" -include "$here/shim.h" -w -g)
clang "${flags[@]}" -DPK_TEST -c "$here/support.m" -o "$out/support-test.o" || exit 1
for t in "$here"/../tests/*.m; do
  n=$(basename "${t%.m}"); [[ $n == *substitutions* ]] && continue
  clang "${flags[@]}" -c "$t" -o "$out/$n.o" && clang "$out/$n.o" "$out/support-test.o" "$out"/NS*.o "$out/client.o" -o "$out/$n" -L"$gcc" $(gnustep-config --gui-libs) || { bad=1; continue; }
  home=$(mktemp -d); echo "$n: $(HOME=$home timeout 20 xvfb-run -a "$out/$n" 2>/dev/null | grep -v "Failed to determine\|XIO\|after .* requests" | cut -c1-400)"; rm -rf "$home"
done; exit $bad
