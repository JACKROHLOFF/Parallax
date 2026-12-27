#!/bin/bash
export TREE=$HOME/darling-tree WORK=$HOME/bare-work; cd /srv/work//srv/parallax/lab/parallel/bare
( . ./env.sh; python3 cc.py CoreFoundation_obj Foundation_obj $CC > /tmp/cc.txt 2>&1 ); if ! grep -q " 0 failed" /tmp/cc.txt; then cut -c1-400 /tmp/cc.txt; exit 1; fi
TOP=900 SHOWN=3 ./calls.sh foundation > /tmp/full.txt 2>&1; grep -E "^foundation|WORSE|^since|accepted" /tmp/full.txt | cut -c1-300
