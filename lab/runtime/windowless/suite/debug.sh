#!/bin/bash
# stand-in: mactest_run.py straight, no sandbox
L=$(cd "$(dirname "$0")/.." && pwd -P); shift; export HOME=$MACLAB_RUN DPREFIX=$MACLAB_RUN.prefix DARLING_ROOTLESS=1; mkdir -p $HOME
exec unshare -m bash -c "mount --make-rprivate /; mkdir -p /darling-src /suite /probes; mount --bind /srv/lab/src/darling-work /darling-src; mount --bind $L/suite /suite; mount --bind $L/probes /probes; cd /; python3 -B /suite/mactest_run.py $1" 2>&1
