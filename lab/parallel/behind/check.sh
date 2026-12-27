#!/bin/bash
# check.sh: applies behind.patch to a copy of the test driver and tries it on a small app in bare/, 25 seconds, no Darling and no Mac. Needs what bare/check/check.sh needs (TREE and WORK set, new.sh done, ld64.lld).
set -euo pipefail; mine=$(cd "$(dirname "$0")" && pwd -P); B=$mine/../bare; . "$B/env.sh"; at=$(mktemp -d); trap 'rm -rf "$at"' EXIT; top=$(cd "$mine/../../../.." && pwd -P); s=lab/mac-suite/suite
mkdir -p "$at/$s" "$at/Fruit.app/Contents/MacOS"; cp "$top/$s"/{explore.h,witness.m,farm_use.py} "$at/$s/"; (cd "$at"; GIT_DIR=/dev/null git apply "$mine/behind.patch"); python3 -c "import ast, sys; ast.parse(open(sys.argv[1]).read())" "$at/$s/farm_use.py"
bash "$B/guest.sh" "$at/$s/witness.m" "$at/witness.o"; UNWIND=no-compact-unwind bash "$B/guest.sh" "$mine/app.m" "$at/app.o"; sed 's/Demo/Fruit/g' "$B/check/Info.plist" > "$at/Fruit.app/Contents/Info.plist"
"$(command -v ld64.lld || command -v ld64.lld-18)" -arch x86_64 -platform_version macos 13.0 14.0 -undefined dynamic_lookup -no_fixup_chains "$at/app.o" -o "$at/Fruit.app/Contents/MacOS/Fruit"
B=$B WITNESS_O=$at/witness.o python3 "$mine/try.py" "$at/Fruit.app"
