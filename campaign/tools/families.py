"""families.py N: cases of one library that share a type of their own belong together. Writes the N most valuable families that aren't done as cases f000... to bcases.json, with their contexts.
Worth of a family: for every app that lacks it, 1/(families it still lacks) squared-ish, so that what finishes an app comes first."""
import json,re,sys,collections,importlib.util,os
from pathlib import Path
cases={r['id']:r for r in json.load(open('/srv/camp/cases.json'))}; acc=json.load(open('/srv/camp/accepted.json')); bad=set(json.load(open('/srv/camp/notaccepted.json'))) if Path('/srv/camp/notaccepted.json').exists() else {'c078','c079'}
acc={k:v for k,v in acc.items() if k not in bad}; todo={i:c for i,c in cases.items() if i not in acc and c['names'][0][1]!='(the library)'}
def types(c):
    t=set()
    for l,n,d in c['names']:
        if n.startswith('_$s'): t|={x for x in re.findall(r'\b(?:\w+\.)*([A-Z]\w+)',d)}
        else: m=re.match(r'_OBJC_\w+_\$_([A-Z]{2,3}[A-Z][a-z]+(?:[A-Z][a-z]+)?)',n) ; t|={m[1]} if m else set()
    return t
T={i:types(c) for i,c in todo.items()}; df=collections.Counter((todo[i]['lib'],x) for i,s in T.items() for x in s); size=collections.Counter(c['lib'] for c in todo.values())
GEN={'View','Text','Binding','Color','String','Bool','Int','Swift','SwiftUI','Image','Label','EmptyView','Never','Array','Optional','Scene','Self','CGPoint','CGRect','CGSize','CGFloat','Hashable','StringProtocol','LocalizedStringKey','Foundation','URL','ViewBuilder','Error','Result','Data','Identifiable','ForEach','Group','Button','Shape','MainActor','ModifiedContent','ViewModifier','AppIntents','Network','Charts','Accelerate','WebKit','UnitPoint','Element','RandomAccessCollection','Date'}
up={i:i for i in todo}
def root(i):
    while up[i]!=i: i=up[i]
    return i
by=collections.defaultdict(list)
for i,s in T.items():
    for x in s-GEN:
        if df[todo[i]['lib'],x]<=14: by[todo[i]['lib'],x].append(i)
    w=todo[i]['what'].split('.'); 
    if len(w)>2: by[todo[i]['lib'],'.'.join(w[:2])].append(i) if w[1] not in('View','EnvironmentValues') else None
for ids in by.values():
    for j in ids[1:]:
        a,b=root(ids[0]),root(j)
        if a!=b and sum(len(todo[k]['names']) for k in todo if root(k) in(a,b))<=46: up[b]=a
fam=collections.defaultdict(list); [fam[root(i)].append(i) for i in todo]
lack=collections.Counter(a for ids in fam.values() for a in {a for i in ids for a in todo[i]['apps']})
libs=collections.Counter(a for c in cases.values() if c['names'][0][1]=='(the library)' for a in c['apps'])
rows=[]
for ids in fam.values():
    apps=sorted({a for i in ids for a in todo[i]['apps']}); v=sum(1/(lack[a]+2*libs[a])**1.5 for a in apps)
    rows.append((v,ids,apps))
rows.sort(key=lambda r:-r[0]); print(len(rows),'families left; apps lacking k families:',sorted(collections.Counter(lack.values()).items())[:9])
E='/srv/camp/bcases.json'; old=[r for r in json.load(open(E)) if r['id'][0]!='f'] if Path(E).exists() else []; out=[]
for k,(v,ids,apps) in enumerate(rows[:int(sys.argv[1])]):
    what=todo[ids[0]]['what']+(f' and {len(ids)-1} related' if len(ids)>1 else '')
    out.append(dict(id=f'f{k:03d}',lib=todo[ids[0]]['lib'],what=what,names=sorted(n for i in ids for n in todo[i]['names']),apps=apps,value=round(v,3),members=ids,plain=sorted({p for i in ids for p in todo[i].get('plain',[])})))
json.dump(old+out,open(E,'w')); json.dump(out,open('/srv/camp/families.json','w'))
for r in out[:40]: print(r['id'],r['value'],len(r['apps']),r['lib'],r['what'],[todo[i]['what'].split('.')[-1] for i in r['members'][1:7]],len(r['names']))
