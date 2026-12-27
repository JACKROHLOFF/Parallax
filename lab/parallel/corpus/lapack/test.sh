#!/bin/bash
# test.sh LAPACK_WIDE.c LAPACK_HOST.c: runs the generated bridges on Linux, against the LAPACK that is installed here (its names are the same as OpenBLAS's), with a stand-in for Darling's way to open a Linux library.
# The bridges are compiled as they are but for the underscore that macOS puts before a C name. GUARD=1 (the default) adds the address sanitizer, which sees a copy that is too short.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
mkdir -p "$work/dispatch"
cat > "$work/dispatch/dispatch.h" <<'H'
typedef long dispatch_once_t;
static inline void dispatch_once_f(dispatch_once_t *once, void *context, void (*f)(void *)) { if (!*once) { *once = 1; f(context); } }
H
cat > "$work/elfcalls.h" <<'H'
#include <stddef.h>
struct elf_calls { void *(*dlopen)(const char *); void *(*dlsym)(void *, const char *); };
H
for f in "$1" "$2"; do sed -e 's/\\"_" EXPORTED/\\"" EXPORTED/g; s/\\", _" BRIDGE/\\", " BRIDGE/; s/__TEXT,__elfoptional/elfoptional/' "$f" > "$work/$(basename "$f")"; done
${CC:-gcc} -g -O1 -w ${GUARD:+-fsanitize=address,undefined} -I "$work" -o "$work/t" "$here/test.c" "$work/$(basename "$1")" "$work/$(basename "$2")" -ldl -lm
"$work/t"
