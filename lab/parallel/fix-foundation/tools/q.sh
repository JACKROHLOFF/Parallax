#!/bin/bash
# q.sh CLASS[,CLASS] [grep]: all differing calls, one line each
export TREE=$HOME/darling-tree WORK=$HOME/bare-work; cd /srv/work//srv/parallax/lab/parallel/bare
[ -n "$NOCC" ] || { ( . ./env.sh; python3 cc.py CoreFoundation_obj Foundation_obj $CC > /tmp/cc.txt 2>&1 ); if ! grep -q " 0 failed" /tmp/cc.txt; then cut -c1-400 /tmp/cc.txt; exit 1; fi; }
ALL=1 TOP=900 SHOWN=9999 ./calls.sh foundation $1 > /tmp/q.txt 2>&1; grep -E "^foundation|WORSE|^since" /tmp/q.txt | cut -c1-400 | head -20
awk '/^ *[0-9]+ [-+]\[/{m=$0;next} /^ *#/{sub(/^ */,"");c=$0;next} /^ *macOS /{sub(/^ */,"");a=$0;next} /^ *Darling /{sub(/^ */,"");print m " " c " | " a " | " $0}' /tmp/q.txt | grep -E -- "${2:-.}" | cut -c1-${W:-300} | head -${N:-60}
