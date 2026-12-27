#!/bin/bash
# t.sh WORD...: compile, then tests for each word (parallel is inside tests.py)
export TREE=$HOME/darling-tree WORK=$HOME/bare-work; cd /srv/work//srv/parallax/lab/parallel/bare; . ./env.sh
python3 cc.py CoreFoundation_obj Foundation_obj $CC > /tmp/cc.txt 2>&1; grep -q " 0 failed" /tmp/cc.txt || { cut -c1-500 /tmp/cc.txt; exit 1; }
for w in "$@"; do python3 tests.py $w > /tmp/t1.txt 2>&1; grep "programs in" /tmp/t1.txt | cut -c1-120; grep -A9 "[1-9][0-9]* no longer" /tmp/t1.txt | grep "external\|frameworks" | cut -c1-420; done
