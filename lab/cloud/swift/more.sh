#!/bin/bash
# more.sh [NAME...]: the libraries of Swift's runtime beside the core (swift.sh more), inside build-shell.sh. Each is compiled whole against the textual interfaces in Darling's src/external/swift/stdlib-modules and linked
# against what is there. _Differentiation is not among them by default: it needs the functions of the Darwin overlay, which Darling builds later.
set -uo pipefail
L=${LAB:-/srv/lab}; S=$L/src/swift-src/Runtimes/Supplemental; X=$L/src/darling-work; SDK=$X/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
O=$L/swift-libs; W=$L/swift-more; mkdir -p "$O" "$W/res" "$W/modules"; for e in shims apinotes; do ln -sfn "$L/swift-compiler/usr/lib/swift/$e" "$W/res/$e"; done; ln -sfn "$(echo "$L"/swift-compiler/usr/lib/clang/*)" "$W/res/clang"
gyb() { python3 "$L/src/swift-src/utils/gyb.py" --line-directive= -DCMAKE_SIZEOF_VOID_P=8 -DSWIFT_ANDROID_LIBRARY= -o "$2" "$1"; }
native() { "$L/swift-tools/${1##* }" -c -target x86_64-apple-macosx13.0 -isysroot "$SDK" -O2 -fvisibility=hidden -fvisibility-inlines-hidden "${@:4}" -o "$3" "$2"; }
cxx=(-std=c++17 -nostdinc++ -isystem "$X/src/external/libcxx/include" -isystem "$X/src/external/libcxxabi/include" -I "$L/src/swift-src/include" -I "$L/src/swift-src/Runtimes/Core/include" -I "$L/swiftbuild/include" -I "$L/src/swift-src/stdlib/include" -I "$L/src/swift-src/stdlib/public/SwiftShims" -DSWIFT_OBJC_INTEROP=1 -DSWIFT_THREADING_DARWIN -DSWIFT_RUNTIME)
new=(); for f in NoncopyableGenerics2 SuppressedAssociatedTypes SE427NoInferenceOnExtension NonescapableTypes LifetimeDependence InoutLifetimeDependence LifetimeDependenceMutableAccessors AllowUnsafeAttribute RawLayout StaticExclusiveOnly Extern; do new+=(-enable-experimental-feature "$f"); done
lib() { # module, link name, then flags -- sources and objects
  local module=$1 name=$2 flags=() given=() a; shift 2; while [[ $1 != -- ]]; do flags+=("$1"); shift; done; shift; for a; do given+=("$a"); done
  "$L/swift-compiler/usr/bin/swiftc" -emit-library -o "$O/lib$name.dylib" -target x86_64-apple-macosx13.0 -sdk "$SDK" -resource-dir "$W/res" -tools-directory "$L/swift-tools" \
    -module-cache-path "$W/cache" -I "$W/modules" -I "$X/src/external/swift/stdlib-modules" -emit-module -emit-module-path "$W/modules/$module.swiftmodule" -swift-version 5 -module-name "$module" -module-link-name "$name" -autolink-force-load -enable-library-evolution -parse-as-library -O -whole-module-optimization -num-threads 2 -suppress-warnings \
    "@$L/swiftbuild/availability-macros.rsp" -runtime-compatibility-version none -Xfrontend -enforce-exclusivity=unchecked "${flags[@]}" "${given[@]}" \
    -L "$O" -L "$L/swift-root/usr/lib" -Xlinker -install_name -Xlinker "/usr/lib/swift/lib$name.dylib" -Xlinker -compatibility_version -Xlinker 1.0.0 > "$W/$name.log" 2>&1 && echo "built $name" || { echo "FAILED $name"; grep -m6 'error:' "$W/$name.log" | cut -c1-300; return 1; }
}

_RegexParser() { lib _RegexParser swift_RegexParser -Xfrontend -disable-implicit-string-processing-module-import -- $(find "$S/StringProcessing/_RegexParser" -name '*.swift'); }
_StringProcessing() { local c=() f; for f in UnicodeData UnicodeScalarProps; do native clang "$S/StringProcessing/_StringProcessing/_CUnicode/$f.c" "$W/$f.o" -I "$S/StringProcessing/_StringProcessing/_CUnicode/include" -I "$L/src/swift-src/stdlib/public/SwiftShims"; c+=("$W/$f.o"); done
  lib _StringProcessing swift_StringProcessing -Xfrontend -disable-implicit-string-processing-module-import -I "$S/StringProcessing/_StringProcessing/_CUnicode/include" -- $(find "$S/StringProcessing/_StringProcessing" -name '*.swift') "${c[@]}" -lswift_RegexParser; }
RegexBuilder() { lib RegexBuilder swiftRegexBuilder -Xfrontend -disable-implicit-string-processing-module-import -- "$S"/StringProcessing/RegexBuilder/*.swift -lswift_StringProcessing -lswift_RegexParser; }
Synchronization() { mkdir -p "$W/sync"; for f in AtomicIntegers AtomicStorage; do gyb "$S/Synchronization/Atomics/$f.swift.gyb" "$W/sync/$f.swift"; done
  lib Synchronization swiftSynchronization "${new[@]}" -enable-builtin-module -strict-memory-safety -- "$S/Synchronization/Cell.swift" "$S"/Synchronization/Atomics/*.swift "$S"/Synchronization/Mutex/{Mutex,DarwinImpl}.swift "$W"/sync/*.swift; }
_Volatile() { lib _Volatile swift_Volatile -parse-stdlib -strict-memory-safety -- "$S/Volatile/Volatile.swift"; }
Observation() { native clang++ "$S/Observation/Sources/Observation/ThreadLocal.cpp" "$W/ThreadLocal.o" "${cxx[@]}"
  lib Observation swiftObservation "${new[@]}" -enable-builtin-module -- "$S"/Observation/Sources/Observation/*.swift "$W/ThreadLocal.o" -lswift_Concurrency; }
Distributed() { native clang++ "$S/Distributed/DistributedActor.cpp" "$W/DistributedActor.o" -I "$S/Distributed/include" "${cxx[@]}" -DSWIFT_TARGET_LIBRARY_NAME=swiftDistributed
  lib Distributed swiftDistributed "${new[@]}" -parse-stdlib -strict-memory-safety -- "$S"/Distributed/*.swift "$W/DistributedActor.o" -lswift_Concurrency; }
_Differentiation() { mkdir -p "$W/diff"; for f in SIMDDifferentiation TgmathDerivatives FloatingPointDifferentiation; do gyb "$S/Differentiation/$f.swift.gyb" "$W/diff/$f.swift"; sed -i 's/^\( *\)import Darwin.C.tgmath/\1import Darwin/' "$W/diff/$f.swift"; done
  lib _Differentiation swift_Differentiation -parse-stdlib "${new[@]}" -- "$S"/Differentiation/*.swift "$W"/diff/*.swift; }
_Builtin_float() { gyb "$S/../Overlay/clang/float.swift.gyb" "$W/float.swift"; lib _Builtin_float swift_Builtin_float -- "$W/float.swift"; }
(($#)) || set -- _Volatile _Builtin_float _RegexParser Synchronization Observation Distributed _StringProcessing RegexBuilder
bad=0; for l; do "$l" || bad=1; done; exit "$bad"
