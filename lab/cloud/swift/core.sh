#!/bin/bash
# core.sh: configures Swift's core libraries (swift.sh core), inside build-shell.sh. Without tracing: Darling's libsystem_trace has no _os_trace_lazy_init_completed_4swift.
set -euo pipefail
L=${LAB:-/srv/lab}; T=$L/swift-tools; X=$L/src/darling-work; llvm=$(dirname "$(readlink -f "$(type -P llvm-ar)")"); SDK=$X/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk
ln -sfn "$LLD/bin/ld64.lld" "$T/ld64.lld"
# The compiler of the lab, and for linking a macOS library LLVM's linker, the libraries already built and the part of compiler-rt that asks for the version of the system.
for c in clang clang++; do cat > "$T/$c" <<END
#!/bin/bash
for a; do case \$a in -c | -E | -S | -fsyntax-only | -print-* | --version | -dM) exec $L/devbuild.tools/shim/$c "\$@" ;; esac; done
exec $L/devbuild.tools/shim/$c "\$@" --ld-path=$T/ld64.lld -mlinker-version=1200 -Wl,-syslibroot,$L/swift-root $T/os_version_check.o
END
chmod +x "$T/$c"; done
"$T/clang" -target x86_64-apple-macosx10.13 -isysroot "$SDK" -O2 -fblocks -w -c "$T/os_version_check.c" -o "$T/os_version_check.o"
cd "$L/src/swift-src/Runtimes/Core"
"$L/tools-cmake3/bin/cmake" -G Ninja -S . -B "$L/swiftbuild" -DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY -DCMAKE_SYSTEM_NAME=Darwin -DCMAKE_SYSTEM_PROCESSOR=x86_64 -DCMAKE_{C,CXX,Swift}_COMPILER_WORKS=YES \
  -DCMAKE_OSX_DEPLOYMENT_TARGET=13.0 -DCMAKE_OSX_ARCHITECTURES= -DSwiftCore_TARGET_VARIANT_DEPLOYMENT_TARGET=16.0 -DCMAKE_OSX_SYSROOT="$SDK" \
  -DCMAKE_C_COMPILER="$T/clang" -DCMAKE_CXX_COMPILER="$T/clang++" -DCMAKE_Swift_COMPILER="$L/swift-compiler/usr/bin/swiftc" -DCMAKE_Swift_FLAGS="-tools-directory $T" \
  -DCMAKE_AR="$llvm/llvm-ar" -DCMAKE_RANLIB="$llvm/llvm-ranlib" -DCMAKE_INSTALL_NAME_TOOL="$llvm/llvm-install-name-tool" -DCMAKE_LINKER="$T/ld64.lld" \
  -DCMAKE_CXX_FLAGS="-nostdinc++ -isystem $X/src/external/libcxx/include -isystem $X/src/external/libcxxabi/include" \
  -DSwiftCore_ENABLE_CONCURRENCY=ON -Ddispatch_IMPLIB="$L/swift-root/usr/lib/libSystem.B.dylib" -DSwiftCore_ENABLE_STDLIB_TRACING=OFF -C cmake/caches/Vendors/Apple/x86_64-MacOSX.cmake
