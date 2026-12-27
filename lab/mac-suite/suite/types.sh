#!/bin/bash
# types.sh: when does a new Mac folder know its file types? About 25 seconds.
D=$MACLAB_DARLING/bin/darling; DB=$DPREFIX/private/var/db/launchservices.db
look() { echo "== $1 at $SECONDS s: $(ls -l "$DB" 2>&1 | tail -1 | tr -s ' ' | cut -d' ' -f5-)"; }
look "before anything"
$D shell /Volumes/SystemRoot/probes/mime.arm64 2>/dev/null | head -1 | cut -c1-120; look "first program"
for w in 2 6 10; do sleep $w; $D shell /Volumes/SystemRoot/probes/mime.arm64 2>/dev/null | head -1 | cut -c1-120; look "after $w s more"; done
ps -eo pid,args | grep -i 'launchservices' | grep -v grep | cut -c1-150
ls -l "$DPREFIX/private/var/db" | head -20
timeout 9 $D shutdown; exit 0
