"""gaps.py ROOT OUT [dev]: strong missing symbols/libraries per dev app, with how many apps share each. The sealed apps are never read."""
import json,sys,collections
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,'/srv/lab/Parallax'); from parallax import survey
root=Path(sys.argv[1]); dev=json.load(open('/srv/camp/split.json'))['dev']
system=survey.System.read([root],'x86_64')
per={}
for t in dev:
    app=next(Path(f'/srv/camp/farmlab/apps/{t}/app').glob('*.app')); per[t]=survey.gaps(app,system,'x86_64')
out={t:sorted([g.kind,g.name,g.library,g.hint] for g in s if not g.weak) for t,s in per.items()}
json.dump(out,open(sys.argv[2],'w'),indent=0)
users=collections.defaultdict(set)
for t,s in out.items():
    for k,n,l,h in s: users[k,n,l].add(t)
print({t:len(s) for t,s in sorted(out.items(),key=lambda x:-len(x[1]))})
lib=collections.Counter(); 
for (k,n,l),a in users.items(): lib[l.split('/')[-1],k]+=1
print(lib.most_common(25)); print(len(users),'distinct')
for (k,n,l),a in sorted(users.items(),key=lambda x:-len(x[1]))[:60]: print(len(a),k,n[:120],l.split('/')[-1])
