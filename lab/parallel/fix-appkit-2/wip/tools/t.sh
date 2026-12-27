#!/bin/bash
# t.sh WORD...: tests for each word (two side by side), only what no longer passes; V=1 also lists the failing
. /srv/work/lane/env.sh; cd $B; . ./env.sh; one() { python3 tests.py $1 > /tmp/t-$1 2>&1; { echo "== $1"; if [[ -n ${V:-} ]]; then grep -v "^ok\b" /tmp/t-$1; else sed -n '/no longer pass/,/programs in/p' /tmp/t-$1; fi; } | cut -c1-250 | tail -${N:-14}; }; export -f one; printf '%s\n' "$@" | xargs -P 3 -I{} bash -c 'one {}'
