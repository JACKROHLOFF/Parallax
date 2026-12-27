#!/bin/bash
# fullrun.sh TAG PARTS: all tests on the parts, tag tTAG (cocotron foundation), mTAG (main), oTAG (the other folders)
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB"; export BUILD=$LAB/builds/all95-lab MACLAB_PARTS=$2 JOBS=4
A="$R/lab/cloud/as-lab.sh python3 $R/lab/mac-suite/tools/alltests.py run"
$A t$1 cocotron foundation > scratch/all-t$1.log 2>&1
$A m$1 main > scratch/all-m$1.log 2>&1
$A o$1 corefoundation libdispatch xnu cfnetwork libc libmalloc libpthread libnotify libkqueue iokitd IOKitUser dyld objc4 libplatform libtrace security tests > scratch/all-o$1.log 2>&1
echo "all runs ended" >> scratch/all-o$1.log
