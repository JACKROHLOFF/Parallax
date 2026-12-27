#!/bin/bash
# asks one question here and counts the lines that are as on macOS: ask-here.sh NAME new|old
cd "$LAB" || exit
q=$1 age=$2 out=scratch/ask-$1-$2.txt
rec=$D/compat/asked/$q.macos
[[ $age == old && -e $D/compat/asked/$q-sdk15.macos ]] && rec=$D/compat/asked/$q-sdk15.macos
mkdir -p "scratch/asks-$age"
cp "$D/compat/asked/$q.m" "scratch/asks-$age/$q-$age.m"
[[ $age == new ]] && sed -i "1i // SDK: 26.0" "scratch/asks-$age/$q-$age.m"
MACLAB_PARTS=$LAB/parts-merged FULL=1 LIMIT=50 TEST_LINES=3000 timeout 58 bash $D/cloud/world.sh in merged bash $D/cloud/t.sh $LAB/scratch/asks-$age/$q-$age.m > $out.raw 2>&1
sed -E '1s/^(ok|FAIL) +[^)]*\) //; s/^     //' $out.raw > $out
python3 - "$out" "$rec" "$q $age" <<'P'
import sys,difflib
a=[l.rstrip() for l in open(sys.argv[2])]; b=[l.rstrip() for l in open(sys.argv[1],errors='replace')]
m=difflib.SequenceMatcher(None,a,b,False); same=sum(x.size for x in m.get_matching_blocks())
print(f'{sys.argv[3]}: {same} of {len(a)} lines as on macOS')
P
