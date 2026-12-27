#!/usr/bin/env bash
# tests.sh SOURCE BUILD: configure and build Indium natively with its own tests, three jobs, lowest priority.
set -e; cmake -G Ninja -S "$1" -B "$2" -DCMAKE_BUILD_TYPE=Release -DENABLE_TESTS=ON > "$2.configure.log" 2>&1 || { tail -20 "$2.configure.log"; exit 1; }
nice -n 19 ninja -C "$2" -j3 -k 0 2>&1 | grep -vE "warning|note:|^\s|In (function|file)" | tail -25
