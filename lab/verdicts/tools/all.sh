#!/bin/bash
# all.sh NAME: the 15,554 recorded Foundation calls (compat/calls) in the real Darling of RT, RT_LAY and PREFIX, held against macOS's answers. 20 s. Needs LAB/calls (generate.py's foundation.m, built by guest.sh, and foundation.cases).
cd /srv/lab/calls; C=$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../../compat/calls" && pwd -P); export PYTHONDONTWRITEBYTECODE=1 TIME=300 GUEST_CASES=/Volumes/SystemRoot$PWD/foundation.cases
mkdir -p out; PARTS=${PARTS:-4} timeout 580 python3 "$C/drive.py" "$PWD/foundation" foundation.cases "out/$1.tsv" bash "$PWD/one.sh"
TOP=${TOP:-15} AGREE=${AGREE:-out/$1.agree} ACCEPT=${ACCEPT:-} python3 "$C/against.py" foundation "out/$1.tsv" foundation.cases > "out/$1.said" 2>&1; head -4 "out/$1.said" | cut -c1-400
