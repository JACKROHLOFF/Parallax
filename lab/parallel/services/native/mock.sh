#!/bin/bash
# mock.sh SERVICE TREE TEST.m SOURCE...: run.sh's build, run beside the mock service of tests/check_SERVICE.py (speech, wifi, share)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd -P); service=$1; shift
py=${PY:-$(for p in python3 python3.12 python3.13 python3.11; do "$p" -c 'import dbus, gi' 2> /dev/null && echo "$p" && break; done || true)}
[[ -e /Volumes/SystemRoot ]] || { mkdir -p /Volumes && ln -s / /Volumes/SystemRoot; } 2> /dev/null || echo "no /Volumes/SystemRoot here (the guest's name for the host's root): what is written there will fail" >&2
program=$(BUILD_ONLY=1 "$here/run.sh" "$@") || { echo "$program"; exit 1; }
ANY=1 timeout "${LIMIT:-60}" "$py" -B "$here/../tests/check_$service.py" "$program" 2> >(grep -v 'fd limit' >&2)
