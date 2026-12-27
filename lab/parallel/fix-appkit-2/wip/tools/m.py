# m.py [regex class/selector] : one line per wrong method, MIN demand, W width
import json,tarfile,collections,sys,os,re
from pathlib import Path
exec(open("/srv/work/lane/causes.py").read().split("def parts")[0].replace("sys.argv[1] if len(sys.argv)>1 else ",""))
import hashlib
p=Path("/srv/work/lane/sent.json")
if not p.exists():
    s=collections.Counter()
    for t in Path(C).parent.joinpath("demand").glob("needs-*.tar.xz"):
        with tarfile.open(t) as f:
            for m in f:
                if m.name.endswith(".json"): s.update(set(json.load(f.extractfile(m)).get("sent",[])))
    p.write_text(json.dumps(s))
sent=json.loads(p.read_text())
sys.argv=["x","appkit"]+sys.argv[1:]
from pools import ARGUMENTS
kinds=list(ARGUMENTS); vals=[ARGUMENTS[k] for k in kinds]
def said(a):
    m=re.fullmatch(r"(\d+):(\d+)",a); return vals[int(m[1])][int(m[2])] if m else a
odd=lambda v: v in("nil","NULL","Nil","NAN","NSNotFound")
d=collections.defaultdict(list); asked=collections.Counter()
pat=re.compile(sys.argv[2]) if len(sys.argv)>2 else None
for n,c in cases.items():
    if not (pat.search(c[0]+" "+c[1]+c[2]) if pat else MINE.match(c[0])): continue
    t=[said(a) for a in c[4:]]
    a,b=mac.get(n),ours.get(n)
    if any(map(odd,t)) or a is None and b is None: continue
    asked[c[0],c[1]+c[2]]+=1
    if a!=b: d[c[0],c[1]+c[2]].append((c[3],t,a,b))
MIN=int(os.environ.get("MIN","5")); W=int(os.environ.get("W","110")); S=int(os.environ.get("SHOWN","1"))
r=sorted((x for x in d if sent.get(x[1][1:],0)>=MIN),key=lambda x:(x[0],-sent.get(x[1][1:],0)))
print(len(r),"methods wrong at",MIN,"+; calls right",sum(asked.values())-sum(map(len,d.values())),"of",sum(asked.values()))
def short(a,b):
    a,b=a or "ends",b or "ends"
    if a.startswith("void ") and b.startswith("void "):
        f=lambda z:[p for p in re.split(r"; (?=\w+=)",z[5:]) if p]
        x,y=f(a),f(b); return "+".join(p for p in x if p not in y)or"void","+".join(p for p in y if p not in x)or"void"
    return a,b
for x in r:
    print(sent.get(x[1][1:],0),x[0],x[1],f"{len(d[x])}/{asked[x]}",end=" ")
    seen=set()
    for q,t,a,b in d[x]:
        a,b=short(a,b)
        if (a[:20],b[:20]) in seen or len(seen)>=S: continue
        seen.add((a[:20],b[:20])); print(f"#{q}({', '.join(z[:40] for z in t)}) M {a[:W]} | D {b[:W]}",end="\n" if S==1 else "\n    ")
    if S>1: print()
