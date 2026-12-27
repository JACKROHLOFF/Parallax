#!/bin/bash
# spans.sh: Onyx2D's blending has a version of its own for ARM (NEON), which this lab's processor can't run. Builds that file for ARM twice, with it and without,
# and lets an emulator compare the two on random pixels. Needs qemu-user-static and gcc-aarch64-linux-gnu (Ubuntu's own packages).
source "${LAB:-/srv/lab}/cloud-env.sh"
here=$(cd "$(dirname "$0")" && pwd -P) O=$LAB/src/darling-work/src/external/cocotron/Onyx2D out=$(mktemp -d); trap 'rm -rf "$out"' EXIT
command -v qemu-aarch64-static aarch64-linux-gnu-gcc > /dev/null || { echo "apt-get install qemu-user-static gcc-aarch64-linux-gnu"; exit 2; }
mkdir -p "$out/plain/Foundation"; echo '#include <stdint.h>
#include <stdbool.h>
#include <math.h>
typedef double CGFloat; typedef bool BOOL;' > "$out/plain/Foundation/Foundation.h"
for h in ApplicationServices/ApplicationServices CoreFoundation/CoreFoundation Foundation/NSObject Foundation/NSObjCRuntime; do mkdir -p "$out/plain/${h%/*}"; echo '#include <Foundation/Foundation.h>' > "$out/plain/$h.h"; done
mkdir -p "$out/plain/Onyx2D"; echo '#include <Foundation/Foundation.h>' > "$out/plain/Onyx2D/O2Geometry.h"  # of the headers only the sums are needed
printf '%s\n' '#include <stdint.h>' 'static inline uint32_t RI_UINT32_MIN(uint32_t a, uint32_t b) { return a < b ? a : b; }' 'static inline int RI_INT_MIN(int a, int b) { return a < b ? a : b; }' 'static inline int RI_INT_MAX(int a, int b) { return a > b ? a : b; }' > "$out/plain/Onyx2D/VGmath.h"
build() { aarch64-linux-gnu-gcc -O2 -w -D__LITTLE_ENDIAN__=1 -DONYX2D_STATIC=static "-DONYX2D_STATIC_INLINE=static inline" -x c -I"$out/plain" -I"$O/include" "$@"; }
names=$(grep -oE '^void O2[A-Za-z0-9_]+' "$O/O2argb8u.m" | cut -c6-); rename=(); for n in $names; do rename+=("-D$n=plain_$n"); done
build -c "$O/O2argb8u.m" -o "$out/fast.o" && build -U__aarch64__ "${rename[@]}" -c "$O/O2argb8u.m" -o "$out/slow.o" && build -static "$here/spans.c" -x none "$out/fast.o" "$out/slow.o" -o "$out/spans" -lm && qemu-aarch64-static "$out/spans"
