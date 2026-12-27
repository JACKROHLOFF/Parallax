# what every native compile needs; for run.sh and replay.sh, which set here, tree and services before
gcc=$(dirname "$(gcc -print-file-name=libobjc.so)")
flags=(-g -O1 -pthread -fobjc-runtime=gcc-4.6 -fblocks -fexceptions -fobjc-exceptions -D_NATIVE_OBJC_EXCEPTIONS -DGNUSTEP -DGNUSTEP_BASE_LIBRARY=1 -DGNU_RUNTIME=1 -D_GNU_SOURCE -DSVC_NATIVE=1 -fconstant-string-class=NSConstantString
  -Wall -Wno-unknown-warning-option -Wno-nullability-completeness -Wno-nonnull -Wno-objc-protocol-method-implementation -Wno-unused-function -Wno-deprecated-declarations -Wno-deprecated-objc-isa-usage -Wno-unused-variable -Wno-objc-method-access -Wno-tautological-pointer-compare
  -Werror=implicit-function-declaration -Werror=objc-method-access -I"$here/shim" -I/usr/include/GNUstep -I"$gcc/include" -I"$services/include" -I"$services/generated" -I"$tree/src/libdarlingdbus/include")
dbus=(-I"${DBUS_INCLUDE:-/usr/include/dbus-1.0}" -I/usr/lib/x86_64-linux-gnu/dbus-1.0/include)
one() { clang "${flags[@]}" "${folders[@]}" "${dbus[@]}" "$@"; }
