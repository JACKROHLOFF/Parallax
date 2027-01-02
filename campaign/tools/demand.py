"""demand.py ROOT OUT: names that 219 recorded apps need and this Darling lacks. Apps of the sealed sets are left out of the ranking; for them only counts are kept."""
import json,sys,collections,hashlib
from pathlib import Path
sys.path.insert(0,'/srv/lab/Parallax'); from parallax import survey
root=Path(sys.argv[1]); N=Path('/srv/camp/needs'); split=json.load(open('/srv/camp/split.json'))
f=Path('/srv/camp/split-needs.json')
if not f.exists():
    names=sorted(p.stem for p in N.glob('*.json') if p.stem not in split['held']+split['dev'])
    names.sort(key=lambda t:hashlib.sha256(b'parallax-needs-2027-01:'+t.encode()).hexdigest()); k=round(len(names)*.4)
    f.write_text(json.dumps({'sealed':sorted(names[:k]),'rank':sorted(names[k:])}))
sp=json.loads(f.read_text()); system=survey.System.read([root],'x86_64'); memo={}
def offers(l,n):
    if (l,n) not in memo: memo[l,n]=system.offers(l,n)
    return memo[l,n]
def lacks(app):
    d=json.load(open(N/f'{app}.json')); out=set()
    if 'x86_64' not in d['archs'] : return None
    for lib,names in d['hard'].items():
        if not lib.startswith(('/usr/lib','/System')): continue
        if system.library(lib) is None: out.add((lib,'(the library)')); continue
        out|={(lib,n) for n in names if not offers(lib,n)}
    return out
res={}
for part in ('rank','sealed'):
    got={a:lacks(a) for a in sp[part]}; got={a:g for a,g in got.items() if g is not None}
    res[part]={'apps':len(got),'complete':sum(not g for g in got.values()),'missing_total':sum(map(len,got.values()))}
    if part=='rank': ranked=got
users=collections.defaultdict(list)
for a,g in ranked.items():
    for x in g: users[x].append(a)
res['names']=[[l,n,sorted(a)] for (l,n),a in sorted(users.items(),key=lambda x:(-len(x[1]),x[0]))]
json.dump(res,open(sys.argv[2],'w'))
print(res['rank'],res['sealed'],len(res['names'])); c=collections.Counter(l.split('/')[-1] for l,n,_ in res['names']); print(c.most_common(20))
for l,n,a in res['names'][:45]: print(len(a),l.split('/')[-1],n[:130])
