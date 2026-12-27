"""For each file of the merged tree that the authors don't have: which of its declarations the authors have somewhere."""
import os,re,subprocess,sys
from collections import defaultdict
W,T=sys.argv[1],sys.argv[2]
decl=re.compile(r"^\s*(?:@[\w.]+(?:\([^)]*\))?\s+)*(?:(?:public|package|open|internal|fileprivate|final|nonisolated|indirect|static|override|dynamic)\s+)*(struct|class|enum|protocol|typealias|func|var|let|extension)\s+([\w.]+|`\w+`)(.*)")
def scan(p):
    r=[];depth=0;ext=None
    for l in open(p,errors="replace"):
        m=decl.match(l)
        if m and len(l)-len(l.lstrip())<=4:
            k,n,rest=m[1],m[2],m[3]
            ind=len(l)-len(l.lstrip())
            if ind==0:
                if k=="extension": ext=n; continue
                if k in("struct","class","enum","protocol","typealias"): r.append(("type",n)); ext=n
                elif k=="func": r.append(("func",n))
            elif ind==4 and k in("func","var") and "public" in l and ext: r.append((ext,n))
            elif ind==4 and k in("struct","class","enum","protocol"): r.append((ext,n))
    return r
def files(root):
    for d,_,fs in os.walk(root):
        for f in fs:
            if f.endswith(".swift"): yield os.path.relpath(os.path.join(d,f),root)
theirs=defaultdict(set); tf=set(files(T))
for f in tf:
    for x in scan(os.path.join(T,f)): theirs[x].add(os.path.basename(f))
for f in sorted(files(W)):
    if f in tf or "Tests" in f: continue
    ds=scan(os.path.join(W,f)); have=[x for x in ds if x in theirs]; no=[x for x in ds if x not in theirs]
    n=lambda x:".".join(map(str,x)) if x[0] not in("type","func") else x[1]
    print("%-88s %2d of %2d theirs | in %s | only ours: %s"%(f,len(have),len(ds),",".join(sorted({b for x in have for b in theirs[x]}))[:90],", ".join(sorted({n(x) for x in no}))[:170]))
