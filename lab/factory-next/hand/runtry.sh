#!/bin/bash
# runtry.sh TAG APP... : applications on the trial version, with the new recorder
cd /srv/lab; source cloud-env.sh
tag=$1; shift
WITNESS_AS=${WITNESS_AS:-witness} FARM_LIST=$LAB/cache/hand/apps-mill.json LIMIT_MB=900 FETCH_SECONDS=400 KEEP_MB=6000 JOBS=${JOBS:-3} GROUP=2 EXPLORE=1 SHUT=1 nice tools/bin/python3 -B $R/lab/farm/farm.py run "$tag" "$LAB/exp/parts/${VERSION:-try}" "$@" > scratch/runtry-$tag.log 2>&1
