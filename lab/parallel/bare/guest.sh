#!/bin/bash
# guest.sh SOURCE OUT.o [FLAG...]: compiles a program or test for the guest with Darling's own SDK, as for run.sh. ARC=1 with automatic reference counting.
S=$TREE/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk; s=$1; o=$2; shift 2
exec clang -target x86_64-apple-macos11 "$@" -c -g0 -O1 -w -nostdinc -fblocks -fobjc-runtime=macosx-11.0 -fexceptions -fobjc-exceptions ${ARC:+-fobjc-arc} -femit-dwarf-unwind=${UNWIND:-always} -D__APPLE__ -D__DYNAMIC__ -DTARGET_OS_MAC=1 -DDARLING -D_GNU_SOURCE -isysroot "$S" -F"$S/System/Library/Frameworks" \
  -F"$S/System/Library/PrivateFrameworks" -iframework "$TREE/framework-include" -isystem "$(clang -print-resource-dir)/include" -I"$TREE/framework-private-include" -isystem "$S/usr/include" -isystem "$TREE/framework-include" -I"$TREE/basic-headers" -I"$TREE/src/include" -o "$o" "$s"
