#!/bin/bash
# compile.sh TREE FILE.m...: compiles files of AppKit (paths under src/external/cocotron/AppKit) or any other file (its whole path) for both processors with Darling's own headers from an unbuilt source tree. Nothing is linked or run.
# OUT=FOLDER keeps the objects. Every line says FILE, processor, ok and the object's size, or shows the first errors.
set -uo pipefail
tree=$(cd "${1:?the combined tree}" && pwd -P); shift; ak=$tree/src/external/cocotron/AppKit; sdk=$tree/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk; out=${OUT:-$(mktemp -d)}; mkdir -p "$out"; bad=0
inc=(-nostdinc -isystem "$(clang -print-resource-dir)/include" -I"$tree/src/include" -I"$tree/basic-headers" -I"$sdk/usr/include" -I"$tree/framework-include" -I"$tree/framework-private-include")
inc+=(-I"$ak" -I"$ak/.." -I"$ak/../CoreText" -I"$ak/../CoreGraphics/WaylandSupport" -I"$ak/../CoreAutoLayout" -I"$ak/include" -I"$ak/private-include")
for d in nib NSColorPicker NSMenu NSTextView NSEvent NSColor RTF NSToolbar NSDrawer; do inc+=(-I"$ak/$d.subproj"); done
[[ -d /usr/include/freetype2 ]] && { mkdir -p "$out/linux"; ln -sfn /usr/include/fontconfig "$out/linux/fontconfig"; inc+=(-idirafter /usr/include/freetype2 -idirafter "$out/linux"); }  # the tree has none of its own
flags=(-x objective-c -std=gnu11 -fblocks -fPIC -O1 -D__APPLE__ -D__DYNAMIC__ -D__MACH__ -D_DARWIN_C_SOURCE -D_POSIX_C_SOURCE -DDARWIN -DTARGET_OS_MAC=1 -DPLATFORM_MacOSX -DDARLING -DOBJC_OLD_DISPATCH_PROTOTYPES=1 -DQD_NO_CURSOR_TYPEDEF -D_LIBC_NO_FEATURE_VERIFICATION
  -include math.h -include stdlib.h -include CoreFoundation/CoreFoundation.h -include Foundation/Foundation.h -fobjc-weak ${WARN:--Wall -Wno-deprecated-declarations -Wno-nullability-completeness -Wno-nonportable-include-path -Wno-objc-protocol-property-synthesis -Wno-undef-prefix -Wno-unused-const-variable})
for f; do for arch in x86_64 arm64; do
  o=$out/$(basename "${f%.m}")-$arch.o
  if clang -target $arch-apple-macos11 "${inc[@]}" "${flags[@]}" -c "$([[ $f == /* ]] && echo "$f" || echo "$ak/$f")" -o "$o" 2> "$o.txt"; then echo "$f $arch ok $(stat -c %s "$o") bytes, $(grep -c "warning:" "$o.txt") warnings"; else echo "$f $arch FAILS"; grep -m ${MOST:-12} "error:" "$o.txt" | sed "s|$tree/||"; bad=1; fi
done; done; exit $bad
