#!/usr/bin/env bash
# streams.sh SOURCE BUILD CASES [CASES...]: run the lists of cases side by side, one sandbox each, with the parts in devparts/ (NOPARTS=1: without).
set -u; L=$(cd "$(dirname "$0")/.." && pwd); S=$1 B=$2; shift 2
[[ -n ${NOPARTS:-} ]] || export MACLAB_PARTS=$L/devparts MACLAB_DARLING_TREE=$L/src/darling-work
for c; do ( python3 -B "$L/suite/maclab.py" "${MODE:-smoke}" "$S" "$B" --only "$c" ${PART:+--part "$PART"} ) & sleep 2; done; wait
