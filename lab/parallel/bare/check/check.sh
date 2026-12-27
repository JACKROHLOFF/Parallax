#!/bin/bash
# check.sh: the loader's own test, 10 seconds: a program and a library, linked as Apple's linker does it, with chained and with classic fixups and only compact unwind; an app with a window that ends by its own button; the event queue
# and the semaphores of apps.c. Needs ld64.lld (LLVM's linker, as Ubuntu's lld-18). In env.sh's setting.
set -euo pipefail; mine=$(cd "$(dirname "$0")" && pwd); . "$mine/../env.sh"; at=$(mktemp -d); trap 'rm -rf "$at"' EXIT; cd "$at"; ld=$(command -v ld64.lld || command -v ld64.lld-18); export UNWIND=no-compact-unwind
g() { bash "$mine/../guest.sh" "$mine/$1" "$2" "${@:3}"; }; link() { "$ld" -arch x86_64 -platform_version macos 13.0 14.0 -undefined dynamic_lookup "$@"; }
g lib.m lib.o; g prog.mm prog.o -std=c++17 -nostdinc++ -isystem "$TREE/src/external/libcxx/include"; g demo.m demo.o; g system.c system.o
wrong=0; same() { if [[ $1 == "$2" ]]; then echo "right   $3"; else echo "WRONG   $3: $1"; wrong=1; fi; }
for how in fixup_chains no_fixup_chains; do
  a=T-$how.app/Contents; mkdir -p "$a/MacOS" "$a/Frameworks"; sed 's/Demo/prog/' "$mine/Info.plist" > "$a/Info.plist"; link -dylib -install_name @rpath/lib.dylib -$how lib.o -o "$a/Frameworks/lib.dylib"; link -$how prog.o "$a/Frameworks/lib.dylib" -rpath @executable_path/../Frameworks -o "$a/MacOS/prog"
  said=$(python3 "$mine/../app.py" "T-$how.app" 2>&1 || true); same "$(echo "$said" | grep -vc '^left')$(echo "$said" | sed -n '1p;$p' | tr '\n' ' ')" "6HELLO, WORLD! 7 5 6 from the queue " "$how: classes, exceptions of both kinds, thread variables, blocks, queues"
  a=Demo-$how.app/Contents; mkdir -p "$a/MacOS" "$a/Frameworks"; cp "$mine/Info.plist" "$a/"; cp T-$how.app/Contents/Frameworks/lib.dylib "$a/Frameworks/"; link -$how demo.o "$a/Frameworks/lib.dylib" -rpath @executable_path/../Frameworks -o "$a/MacOS/Demo"
  same "$(python3 "$mine/../app.py" "Demo-$how.app" 2>/dev/null | tail -1)" "ends by its button" "$how: an app with a table and a button"; done
p=$(LIBS=base python3 "$mine/../world.py" /Users/bare/bin/check-system "$at/system.o"); same "$("$p")" "all right" "kqueue, semaphores"; exit $wrong
