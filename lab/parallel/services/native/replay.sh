#!/bin/bash
# replay.sh FRAMEWORK FOLDER [SOURCE|-IFOLDER]...: asks a framework's code everything that genuine macOS was asked (factory/objc/learned/FRAMEWORK.jsonl.xz) and counts how many answers are macOS's, here on Linux: no Mac,
# no Darling, no build of Darling; about a minute. FOLDER has the framework's include and src (a framework of Darling's tree, or what the factory wrote). Every .m in src is compiled side by side; what can't be compiled
# here is left out and counted (its classes then answer {"none":"class"}). RECORDING=learned/fresh or learned/real asks those questions. EACH=n shows the first n wrong answers, CAUSES=n what is wrong most often.
# BESIDE=folder of frameworks: their headers are there for the asking. COMMON=folder keeps what is the same for every framework, for the next one. WORK=folder keeps what was built. The factory's own probe.m, drive.py and ask.py do the asking and the counting, so the number is the one that "ask.py here" gives in Darling, less what GNUstep's Foundation does otherwise
# than Apple's or Darling's: a wrong answer here is a hint, a right one is right for the code of the framework.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); name=$1; folder=$(cd "$2" && pwd -P); shift 2; tree=${DARLING:?the Darling tree, for libdarlingdbus}; services=$here/../libdarlingservices
objc=${FACTORY:-$here/../../../factory/objc}; out=${WORK:-$(mktemp -d)}; mkdir -p "$out"; . "$here/flags.sh"
folders=(); sources=("$folder"/src/*.m); [[ ! -f $folder/manual.m ]] || sources+=("$folder/manual.m"); folders=(-I"$folder/include" -I"$folder/src")
[[ -z ${BESIDE:-} ]] || for x in "$BESIDE"/*/include; do folders+=(-idirafter "$x"); done
for x; do case $x in -*) folders+=("$x") ;; *) sources+=("$x") ;; esac; done
rm -rf "$out/hoisted" "$out"/*.o "$out"/*.err; mapfile -t sources < <(python3 "$here/hoist.py" "$out/hoisted" "$folder/include" -- "${sources[@]}")
folders=(-I"$out/hoisted/include" -I"$out/hoisted/src" "${folders[@]}")
export out; compile() { local s=$1 o=$2/$(basename "$1").o; shift 2; "$@" -c "$s" -o "$o" 2> "$o.err" && rm "$o.err" || true; }; export -f compile
# What is the same for every framework: Foundation, read once and with its generics as loose as Apple's; the services, the runner and the probe
common=${COMMON:-$out/common}
if [[ ! -f $common/done ]]; then
  mkdir -p "$common/Foundation"; rm -f "$common"/*.o
  grep -lE 'KeyT:id<NSCopying>|@interface NSMeasurement ' /usr/include/GNUstep/Foundation/*.h | while read -r x; do sed -E 's/KeyT:id<NSCopying>/KeyT/g; s/@interface NSMeasurement :/@interface NSMeasurement<UnitType> :/' "$x" > "$common/Foundation/${x##*/}"; done
  one=(clang -w -DSVC_REPLAY -I"$common" "${flags[@]}" -fno-objc-arc -O0 -g0 -Wno-error "${dbus[@]}")
  "${one[@]}" -x objective-c-header "$here/shim/prefix.h" -o "$common/prefix.pch"
  { printf '%s\0' "$services"/svc_*.c "$services"/generated/svc_*.c "$tree/src/libdarlingdbus/darling_dbus.c"; } | xargs -0 -P "${JOBS:-$(nproc)}" -I{} bash -c 'compile "$@"' _ {} "$common" "${one[@]}"
  "${one[@]}" -include "$here/shim/prefix.h" -c "$here/runner.m" -o "$common/runner.m.o"; "${one[@]}" -c "$here/blocks.m" -o "$common/blocks.m.o"
  "${one[@]}" -include "$here/probe-shim.h" -include "$here/shim/prefix.h" -Dmain=run_test -c "$objc/probe.m" -o "$common/probe.m.o"; touch "$common/done"
fi
# (its own headers before the shims, which have a few words of other frameworks)
one=(clang -w -DSVC_REPLAY -I"$common" "${folders[@]}" "${flags[@]}" -fno-objc-arc -O0 -g0 -Wno-error "${dbus[@]}")
{ printf '%s\0' "${sources[@]}"; } | xargs -0 -P "${JOBS:-$(nproc)}" -I{} bash -c 'compile "$@"' _ {} "$out" "${one[@]}" -include-pch "$common/prefix.pch"
link() { clang -rdynamic -o "$out/probe" "$out"/*.o "$common"/*.o -L"$gcc" -lgnustep-base -lobjc -lpthread -lm -ldl -Wl,--allow-multiple-definition "$@"; }
# What isn't there (other frameworks, sources that can't be compiled here) becomes a place full of zeros: a constant that is nil; who calls it ends that one session
if ! link 2> "$out/link.log"; then
  grep -oE "undefined reference to .[A-Za-z_][A-Za-z0-9_\$]*" "$out/link.log" | sed 's/.*[^A-Za-z0-9_$]//' | sort -u > "$out/missing";
  # (a class of which only the name is there is an empty one: others may stand on it)
  { echo '#import <Foundation/Foundation.h>'; sed -n 's/^__objc_class_name_//p' "$out/missing" | while read -r x; do grep -q "^@interface $x " "$here/shim/prefix.h" || echo "@interface $x : NSObject @end"; echo "@implementation $x @end"; done; } > "$out/empty.m"; "${one[@]}" -c "$out/empty.m" -o "$out/empty.o"; sed -i '/^__objc_class_name_/d' "$out/missing"
  { echo '.data'; sed 's/.*/.globl &\n&: .zero 64/' "$out/missing"; echo '.section .note.GNU-stack,"",@progbits'; } > "$out/missing.s"; clang -c "$out/missing.s" -o "$out/missing.o"; link
fi
set +o pipefail; echo "$name: $(ls "$out"/*.m.o 2> /dev/null | wc -l) sources compiled, $(ls "$out"/*.err 2> /dev/null | wc -l) not" >&2; set -o pipefail
OUT=$out OBJC=$objc python3 "$here/replay.py" "$name"
