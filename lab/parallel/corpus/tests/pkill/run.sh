#!/bin/bash
# run.sh PKILL-FOLDER: builds Darling's pkill.c with our sysmon.c for Linux (kernel and libxpc from mock.c) and holds what it does against real processes. PKILL-FOLDER: src/external/adv_cmds/pkill of a patched tree.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); src=$(cd "$1" && pwd); t=$(mktemp -d); trap 'kill $(jobs -p) 2>/dev/null; rm -rf "$t"' EXIT
clang -w -fblocks -D_GNU_SOURCE -D__APPLE__ -include "$here/shim/mock.h" -I"$here/shim" -I"$src" -o "$t/pkill" "$src/pkill.c" "$src/sysmon.c" "$here/mock.c"
ln "$t/pkill" "$t/pgrep"; cp "$(command -v sleep)" "$t/My App-service"
"$t/My App-service" 61 & a=$!; sleep 0.05; "$t/My App-service" 62 & b=$!; sleep 0.2
ok=0; is() { if [[ $2 == "$3" ]]; then ok=$((ok + 1)); else echo "WRONG $1: '$2' instead of '$3'"; exit 1; fi; }
is "-x whole name" "$("$t/pgrep" -x 'My App-service' | sort -n | tr '\n' ' ')" "$(printf '%s\n' $a $b | sort -n | tr '\n' ' ')"
is "-x part of a name" "$("$t/pgrep" -x 'My App' || echo none)" none
is "-f arguments" "$("$t/pgrep" -f 'My App-service 62')" $b
is "-n newest" "$("$t/pgrep" -n 'My App-serv')" $b
is "-o oldest" "$("$t/pgrep" -o 'My App-serv')" $a
is "-P parent" "$("$t/pgrep" -P $$ -f 'service 61')" $a
is "-qf quiet" "$("$t/pgrep" -qf 'service 61'; echo $?)" 0
is "nobody, exit code" "$("$t/pgrep" -x nobodyhasthisname; echo $?)" 1
is "-l long" "$("$t/pgrep" -l -f 'service 61' | grep -c "^$a ")" 1
"$t/pkill" -KILL -f 'My App-service 61'; wait $a 2>/dev/null || is "pkill -KILL" $? 137
"$t/pkill" -x 'My App-service'; wait $b 2>/dev/null || is "pkill sends TERM" $? 143
echo "$ok checks of pkill and pgrep are right"
