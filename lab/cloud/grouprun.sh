#!/bin/bash
# grouprun.sh TAG PARTS GROUP...: the tests of some folders on the parts
source "${LAB:-/srv/lab}/cloud-env.sh"; cd "$LAB"; tag=$1; export BUILD=$LAB/builds/all95-lab MACLAB_PARTS=$2 JOBS=${JOBS:-3}; shift 2
$R/lab/cloud/as-lab.sh python3 $R/lab/mac-suite/tools/alltests.py run "$tag" "$@" > "scratch/all-$tag.log" 2>&1
echo "all runs ended" >> "scratch/all-$tag.log"
