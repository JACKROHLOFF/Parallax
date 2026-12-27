#!/bin/bash
# go.sh CLASS,CLASS [regex]: compile, ask, show
. /srv/work/lane/env.sh; cd $B; . ./env.sh
python3 cc.py AppKit_obj UIFoundation ${ALSO:-} 2>&1 | grep -v "dbus\|^ *$" | tail -${CT:-12}
MACOS=/srv/work/lane/mac.tsv TOP=0 WORSE=${WORSE:-12} ./calls.sh appkit "$1" | grep -v "^appkit: 17664\|ended the program"
[[ -z ${2:-} ]] || (cd /srv/work/lane; sed 's#ours=load(open(sys.argv\[1\] if len(sys.argv)>1 else W+"/appkit.tsv"#ours=load(open(W+"/appkit-some.tsv"#' causes.py > causes2.py; sed 's#lane/causes.py#lane/causes2.py#' m.py > m2.py; sed 's#lane/causes.py#lane/causes2.py#; s#lane/m.py#lane/m2.py#' raw.py > raw2.py; python3 raw2.py "$2" | grep "| D" | cut -c1-${W:-210} | head -${H:-30})
