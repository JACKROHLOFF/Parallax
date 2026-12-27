#!/bin/bash
# guest-compile.sh TREE FILE...: compiles sources for Darling's guest without building Darling: Darling's own SDK and headers, both processors, into Mach-O objects that are thrown away (KEEP=folder keeps them).
# It proves types, selectors and declarations; it links nothing and runs nothing. MORE="-I..." adds flags, DBUS_INCLUDE as in run.sh. Files under AppKit get AppKit's private headers, and everything is compiled
# as Darling does (no ARC unless ARC=1). Known noise of Darling's headers is not shown; what is shown is counted.
set -uo pipefail
tree=$(cd "${1:?the Darling tree}" && pwd -P); shift; keep=${KEEP:-$(mktemp -d)}; bad=0; sdk=$tree/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk; src=$tree/src
res=$(clang -print-resource-dir)
base=(-c -g0 -O1 -nostdinc -fblocks -fobjc-runtime=macosx-11.0 -fexceptions -fobjc-exceptions -fvisibility=default -Wall -Wno-unknown-warning-option -Wno-nullability-completeness -Wno-undef-prefix -Wno-deprecated-declarations -Wno-expansion-to-defined
  -Wno-unused-function -Wno-objc-protocol-method-implementation -Werror=objc-method-access -Werror=incomplete-implementation -Werror=implicit-function-declaration -Werror=incompatible-pointer-types -Werror=int-conversion -D__APPLE__ -D__DYNAMIC__ -DTARGET_OS_MAC=1 -DDARLING -D_GNU_SOURCE
  -isysroot "$sdk" -F"$sdk/System/Library/Frameworks" -F"$sdk/System/Library/PrivateFrameworks" -iframework "$tree/framework-include")
[[ -z ${ARC:-} ]] || base+=(-fobjc-arc)
for d in ${MORE:-}; do base+=("$d"); done
includes=(-isystem "$res/include" -I"$tree/framework-private-include" -I"$src/libdarlingservices/include" -I"$src/libdarlingservices/generated" -I"$src/libdarlingdbus/include" -isystem "$sdk/usr/include" -isystem "$tree/framework-include" -I"$tree/basic-headers" -I"$src/include")
[[ -z ${DBUS_INCLUDE:-} ]] || includes+=(-idirafter "$DBUS_INCLUDE")
one() { # CPU FILE
  local cpu=$1 f=$2 own=() d a err; d=$(dirname "$f"); err=$(mktemp); case $f in
    */cocotron/AppKit/*) a=$src/external/cocotron; own=(-include math.h -include stdlib.h -include CoreFoundation/CoreFoundation.h -include Foundation/Foundation.h -DQD_NO_CURSOR_TYPEDEF -I"$a/AppKit/include" -I"$a/AppKit/private-include" -I"$a/AppKit/include/AppKit" -I"$a/AppKit" -I"$a" -I"$d" -I"$a/AppKit/NSMenu.subproj") ;;
    */frameworks/*/src/*) own=(-I"${d%%/src*}/include" -I"$d" -I"${d%%/src/*}/src") ;;
  esac
  if ! clang -target "$cpu-apple-macos11" "${base[@]}" "${own[@]}" "${includes[@]}" -o "$keep/$(basename "$f").$cpu.o" "$f" 2> "$err"; then
    echo "$cpu $(basename "$f"): $(grep -c error: "$err") errors"$'\n'"$(grep -E 'error:' "$err" | sed "s|$tree/||" | cut -c1-230 | head -"${ERRORS:-6}")"; rm -f "$err"; return 1
  fi
  echo "$cpu $(basename "$f"): compiled$(grep "warning:" "$err" | grep -F "$(basename "$f")" | sed 's/^[^ ]*: warning/\n  warning/' | cut -c1-200)"; rm -f "$err"
}
# as many at a time as there are processors; the answers come in the order in which they are ready
for f; do for cpu in x86_64 arm64; do
  while (($(jobs -rp | wc -l) >= $(nproc))); do wait -n || bad=1; done
  one "$cpu" "$f" &
done; done
while [[ -n $(jobs -p) ]]; do wait -n || { r=$?; [[ $r = 127 ]] && break; bad=1; }; done
exit $bad
