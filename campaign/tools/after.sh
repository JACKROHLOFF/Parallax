#!/bin/bash
# after.sh LAYER ROOT: installs what the layer built into a copy of the nightly, checks the names in the linked libraries, and runs the development apps
l=$1 r=$2; cd /srv/camp; cp out/libs-now.json out/libs-$l.json
python3 - $l $r <<'P'
import json,subprocess,sys,os
l,r=sys.argv[1:]; m=json.load(open(f'/srv/camp/out/libs-{l}.json')); B=f'/srv/camp/out/layers/{l}/bu'; a=[]; miss=[]
for o,i in {**m,'src/startup/mldr/mldr':'/usr/libexec/darling/mldr'}.items():
    (a.append(f'{B.lstrip("/")}/{o}=libexec/darling{i}') if os.path.exists(f'{B}/{o}') else miss.append(o))
print('unchanged:',miss); subprocess.run(['python3','/srv/camp/mkroot.py',r,'/',*a],check=True)
P
R=/srv/camp/roots/$r/libexec/darling
python3 demand.py $R demand-$r.json | head -1 | cut -c1-200 &
python3 gaps.py $R gaps-$r.json | head -1 | cut -c1-900 &
wait
python3 apprun.py --root /srv/camp/roots/$r --out /srv/camp/t/$r --set dev --rounds ${3:-1} --jobs 8 --seconds 35
python3 show.py t/$r | grep -E '^(\*\*|--)' | cut -c1-260; python3 score.py t/$r
