#!/usr/bin/env bash
# spy.sh BUILD [PARTS]: a parts folder (see sandbox.sh) in which the build's own, unmodified darlingserver starts with server_spy.c inside. Prints its name.
set -euo pipefail; L=$(cd "$(dirname "$0")/.." && pwd); at=$L/cache/spy/$(basename "$1")${2:+-$(basename "$2")}; own=$(realpath -e "$1/darling/opt/bin/darlingserver"); [[ ! -f ${2:-}/bin/darlingserver ]] || own=$2/bin/darlingserver
rm -rf "$at"; mkdir -p "$at/parts/bin"; [[ -z ${2:-} ]] || cp -r "$2/." "$at/parts/"
gcc=$(ls /nix/store/*gcc-wrapper-1*/bin/gcc | tail -1); "$gcc" -O1 -g -fPIC -shared -o "$at/server_spy.so" "$L/suite/server_spy.c" -ldl
cp "$own" "$at/darlingserver"
in=/cache/spy/$(basename "$at"); printf '#!/bin/bash\nLD_PRELOAD=%s/server_spy.so exec %s/darlingserver "$@"\n' "$in" "$in" > "$at/parts/bin/darlingserver"; chmod +x "$at/parts/bin/darlingserver" "$at/darlingserver"
echo "$at/parts"
