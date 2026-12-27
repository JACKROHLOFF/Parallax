#!/bin/bash
# with and without the two repairs: the tests they are about, then every test around them
set -u; P=/srv/lab/whole-new; R=$P/results; mkdir -p $R; D=/srv/fresh/src/darling/src
cat > $R/aim.txt <<T
external/cocotron/tests/appkit-application-main-without-nib.m
external/cocotron/tests/appkit-command-line-documents.m
external/cocotron/tests/appkit-window-set-key-view-loop-needs-recalc.m
T
echo external/foundation/tests/nsxpc-endpoint-leak.m > $R/xpc.txt
(cd $D; ls external/cocotron/tests/*.m external/foundation/tests/*.m | grep -iE "window|key|loop|bundle|principal|tab|responder|panel|application|nib|sheet|document|focus") > $R/around.txt
run(){ V=$1 TAG=$2 RUNS=$3 LIMIT=$4 BASE=$5 python3 /srv/lab/whole-ab.py $6 $R/$2; }
A=/srv/fresh/variants/without B=$P/fair
export N=3; run $A aim-a 5 60 200 $R/aim.txt & run $B aim-b 5 60 210 $R/aim.txt & run $A xpc-a 2 900 220 $R/xpc.txt & wait %1 %2; export N=4
run $A around-a 1 60 230 $R/around.txt & run $B around-b 1 60 240 $R/around.txt & wait
python3 - $R <<P
import sys
R=sys.argv[1]; rd=lambda t:{l.split('\t')[0]:l.rstrip('\n').split('\t') for l in open(f'{R}/{t}/whole.tsv')}
a,b=rd('around-a'),rd('around-b'); d=[n for n in a if a[n][1:3]!=b[n][1:3]]
open(f'{R}/again.txt','w').write('\n'.join(d)+'\n'); print(len(a),'tests around,',sum(a[n][2]=='0'==b[n][2] for n in a),'pass in both,',len(d),'differ')
P
[ -s $R/again.txt ] && { run $A again-a 4 60 200 $R/again.txt & run $B again-b 4 60 210 $R/again.txt & wait; }
for t in aim-a aim-b xpc-a again-a again-b; do echo "== $t"; cat $R/$t/whole.tsv; done
